"""Valida e publica o lote sintético local de movimentos de conta."""

import argparse
from contextlib import closing
import csv
from decimal import Decimal
import io
import json
from pathlib import Path
import re
import sqlite3
import sys

from contas import ARTIFACTS, ROOT, artefato
from customer_geography import schema
from produtos_calendario import DATABASE as CALENDARIO_DB


CSV = ROOT / "fixtures/movimentos/v1.csv"
DATABASE = ARTIFACTS / "movimentos.sqlite3"
CONTAS_DB = ARTIFACTS / "contas.sqlite3"
DDL = ROOT / "sql/local/006_movimentos.sql"
APP_ID = 1111773262
SOURCE = "synthetic.movimento.v1"
FIELDS = ("id_movimento", "id_conta", "dt_movimento", "vl_movimento", "cd_moeda")
CONTAS = {"CTA-001", "CTA-002", "CTA-003"}
DATAS = {"2026-03-25", "2026-03-27", "2026-03-30", "2026-03-31"}
VALOR = re.compile(r"[+-]?[0-9]{1,16}(?:\.[0-9]{1,2})?")


def ler_movimentos(payload, id_artefato):
    reader = csv.reader(io.StringIO(payload.decode("utf-8"), newline=""), strict=True)
    if tuple(next(reader, ())) != FIELDS:
        raise ValueError("cabeçalho de movimentos inválido")

    bronze, silver, ids = [], [], set()
    for numero, campos in enumerate(reader, 1):
        if len(campos) != len(FIELDS):
            raise ValueError(f"quantidade de campos inválida no registro {numero}")
        movimento, conta, data, valor, moeda = campos
        if not re.fullmatch(r"[A-Z0-9_-]+", movimento):
            raise ValueError(f"identificador de movimento inválido no registro {numero}")
        if movimento in ids:
            raise ValueError(f"movimento duplicado: {movimento}")
        if conta not in CONTAS or data not in DATAS or moeda != "BRL":
            raise ValueError(f"conta, data ou moeda fora do recorte no registro {numero}")
        if not VALOR.fullmatch(valor):
            raise ValueError(f"valor decimal inválido no registro {numero}")

        ids.add(movimento)
        bronze.append((id_artefato, numero, *campos))
        silver.append((movimento, conta, data, format(Decimal(valor), ".2f"), moeda, id_artefato, numero))
    if not silver:
        raise ValueError("arquivo sem movimentos")
    return bronze, silver


def conferir_referencias(silver, contas_db, calendario_db):
    with closing(sqlite3.connect(contas_db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        contas = {row[0] for row in db.execute("SELECT id_conta FROM silver_conta")}
    with closing(sqlite3.connect(calendario_db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        datas = {row[0] for row in db.execute("SELECT dt_data FROM dm_data")}

    if ausentes := {row[1] for row in silver} - contas:
        raise ValueError(f"contas ausentes na referência: {sorted(ausentes)}")
    if ausentes := {row[2] for row in silver} - datas:
        raise ValueError(f"datas ausentes no calendário: {sorted(ausentes)}")


def carregar(database, payload, contas_db, calendario_db):
    if database.exists() and any(database.samefile(path) for path in (contas_db, calendario_db)):
        raise ValueError("o banco de saída deve ser diferente das referências")
    raw = artefato(SOURCE, payload)
    bronze, silver = ler_movimentos(payload, raw[0])
    conferir_referencias(silver, contas_db, calendario_db)
    dados = {"raw_artefato": [raw], "bronze_movimento": bronze, "silver_movimento": silver}

    ddl = DDL.read_text(encoding="utf-8")
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.executescript(ddl)
        expected_schema = schema(reference)

    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database, isolation_level=None)) as db, db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        stamp = tuple(db.execute("PRAGMA " + name).fetchone()[0] for name in ("application_id", "user_version"))
        existing = schema(db)
        if not existing and stamp == (0, 0):
            for statement in ddl.split(";"):
                if statement.strip():
                    db.execute(statement)
            db.execute(f"PRAGMA application_id={APP_ID}")
            db.execute("PRAGMA user_version=1")
            for table, rows in dados.items():
                parameters = ", ".join("?" for _ in rows[0])
                db.executemany(f"INSERT INTO {table} VALUES ({parameters})", rows)
            mode = "carga"
        elif stamp == (APP_ID, 1) and existing == expected_schema:
            mode = "replay"
        else:
            raise ValueError("banco de outro layout ou versão")

        for table, rows in {**dados, "ft_movimento": silver}.items():
            if sorted(db.execute(f"SELECT * FROM {table}").fetchall()) != sorted(rows):
                raise ValueError(f"conteúdo divergente em {table}; use outro banco para outro lote")

    return {"modo": mode, "movimentos": len(silver), "contas": len({row[1] for row in silver}),
            "datas": len({row[2] for row in silver}), "id_artefato": raw[0], "hash_sha256": raw[2]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--csv", type=Path, default=CSV)
    parser.add_argument("--contas-db", type=Path, default=CONTAS_DB)
    parser.add_argument("--calendario-db", type=Path, default=CALENDARIO_DB)
    args = parser.parse_args(argv)
    try:
        if args.database.exists() and args.database.samefile(args.csv):
            raise ValueError("CSV e banco de saída devem ser arquivos diferentes")
        report = carregar(args.database, args.csv.read_bytes(), args.contas_db, args.calendario_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Movimentos: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
