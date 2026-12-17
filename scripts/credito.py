"""Publica o lote sintético local de crédito em uma transação SQLite."""

import argparse
from contextlib import closing
import csv
from datetime import date
from decimal import Decimal
import io
import json
from pathlib import Path
import re
import sqlite3
import sys

from contas import ARTIFACTS, ROOT, artefato
from customer_geography import schema
from databricks_customer_geography import open_snapshot
from produtos_calendario import DATABASE as PRODUTOS_DB, calendario


DATABASE = ARTIFACTS / "credito.sqlite3"
CLIENTES_DB = ARTIFACTS / "customer_geography_scale_pilot.sqlite3"
FIXTURES = ROOT / "fixtures/credito"
DDL = ROOT / "sql/local/007_credito.sql"
APP_ID = 1111773263
PUBLICACAO = "1d69d143feaef2b3cce33376b7312928d7ce5650f9a2cba599024c2d519686f8"
FIELDS = {
    "modalidade": ("cd_modalidade", "nm_modalidade"),
    "contrato": ("id_contrato", "id_cliente", "cd_modalidade", "dt_contrato", "vl_contratado", "cd_moeda"),
    "parcela": ("id_parcela", "id_contrato", "nr_parcela", "dt_vencimento", "vl_parcela", "cd_moeda"),
    "pagamento": ("id_pagamento", "id_parcela", "dt_pagamento", "vl_pago", "cd_moeda"),
}
VIEWS = {"modalidade": "dm_modalidade", "contrato": "ft_contrato", "parcela": "ft_parcela", "pagamento": "ft_pagamento"}
IDENTIFICADOR = re.compile(r"[A-Z0-9_-]+")
VALOR = re.compile(r"[+-]?[0-9]{1,16}(?:\.[0-9]{1,2})?")


def ler_registros(entidade, payload, fields=None):
    reader = csv.reader(io.StringIO(payload.decode("utf-8"), newline=""), strict=True)
    if fields is None:
        fields = FIELDS[entidade]
    if tuple(next(reader, ())) != fields:
        raise ValueError(f"cabeçalho inválido: {entidade}")
    rows = [tuple(row) for row in reader]
    if not rows:
        raise ValueError(f"arquivo sem registros: {entidade}")
    for numero, row in enumerate(rows, 1):
        if len(row) != len(fields) or any(not field.strip() for field in row):
            raise ValueError(f"campos inválidos em {entidade}, registro {numero}")
    return rows


def valor_tipado(campo, valor):
    if campo.startswith("vl_"):
        if not VALOR.fullmatch(valor):
            raise ValueError(f"decimal inválido em {campo}")
        return format(Decimal(valor), ".2f")
    if campo.startswith("dt_"):
        data = date.fromisoformat(valor)
        inicio, fim = ((date(2026, 3, 1), date(2026, 3, 31)) if campo == "dt_contrato"
                       else (date(2026, 4, 1), date(2026, 6, 30)))
        if data.isoformat() != valor or not inicio <= data <= fim:
            raise ValueError(f"data fora do recorte em {campo}")
    elif campo == "nr_parcela":
        if not re.fullmatch(r"[1-9][0-9]{0,18}", valor) or int(valor) > 2**63 - 1:
            raise ValueError("número de parcela inválido")
        return int(valor)
    elif campo == "cd_moeda":
        if valor != "BRL":
            raise ValueError("moeda fora do recorte")
    elif campo.startswith(("id_", "cd_")) and not IDENTIFICADOR.fullmatch(valor):
        raise ValueError(f"identificador inválido em {campo}")
    return valor


def ler_referencias(clientes_db, calendario_db):
    with closing(open_snapshot(clientes_db)) as db:
        release = db.execute(
            "SELECT reference_date, revision FROM dataset_release WHERE release_id = ?", (PUBLICACAO,),
        ).fetchone()
        if release is None or tuple(release) != ("2026-03-31", 1):
            raise ValueError("publicação de clientes fora do recorte")
        clientes = {row[0] for row in db.execute(
            "SELECT customer_id FROM silver_customer_geography WHERE release_id = ?", (PUBLICACAO,),
        )}
    with closing(sqlite3.connect(calendario_db.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        dates = db.execute("SELECT * FROM dm_data ORDER BY dt_data").fetchall()
    if dates != list(calendario()):
        raise ValueError("calendário de origem difere dos 90 dias publicados")
    return clientes, dates + list(calendario(date(2026, 4, 1), date(2026, 6, 30)))


def preparar(payloads, clientes_db, calendario_db):
    clientes, datas = ler_referencias(clientes_db, calendario_db)
    dados = {"raw_credito": [], "dm_data": datas}
    for entidade, campos in FIELDS.items():
        payload = payloads[entidade]
        bruto = artefato(f"synthetic.credito.{entidade}.v1", payload)
        dados["raw_credito"].append(bruto)
        bronze = []
        silver = []
        for numero, row in enumerate(ler_registros(entidade, payload), 1):
            tipados = tuple(valor_tipado(campo, valor) for campo, valor in zip(campos, row, strict=True))
            if entidade == "contrato":
                if tipados[1] not in clientes:
                    raise ValueError(f"cliente ausente na publicação: {tipados[1]}")
                tipados += (PUBLICACAO,)
            bronze.append((bruto[0], numero, *row))
            silver.append((*tipados, bruto[0], numero))
        dados[f"bronze_{entidade}"] = bronze
        dados[f"silver_{entidade}"] = silver
    return dados


def carregar(database, payloads, clientes_db, calendario_db):
    dados = preparar(payloads, clientes_db, calendario_db)
    mode = gravar(database, dados, DDL, APP_ID, VIEWS)
    return {"modo": mode, "artefatos": len(dados["raw_credito"]), "datas": len(dados["dm_data"]),
            **{view: len(dados[f"silver_{name}"]) for name, view in VIEWS.items()}}


def gravar(database, dados, ddl_path, app_id, views, *, projecoes=None):
    ddl = ddl_path.read_text(encoding="utf-8")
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
            db.execute(f"PRAGMA application_id={app_id}")
            db.execute("PRAGMA user_version=1")
            for tabela, rows in dados.items():
                marks = ", ".join("?" for _ in rows[0])
                db.executemany(f"INSERT INTO {tabela} VALUES ({marks})", rows)
            mode = "carga"
        elif stamp == (app_id, 1) and existing == expected_schema:
            mode = "replay"
        else:
            raise ValueError("banco de outro layout ou versão")
        expected = {**dados, **{view: dados[f"silver_{name}"] for name, view in views.items()}, **(projecoes or {})}
        for tabela, rows in expected.items():
            if sorted(db.execute(f"SELECT * FROM {tabela}").fetchall()) != sorted(rows):
                raise ValueError(f"conteúdo divergente em {tabela}")
        if db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("integridade referencial inválida no lote")
    return mode


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--fixtures", type=Path, default=FIXTURES)
    parser.add_argument("--clientes-db", type=Path, default=CLIENTES_DB)
    parser.add_argument("--calendario-db", type=Path, default=PRODUTOS_DB)
    args = parser.parse_args(argv)
    try:
        paths = {name: args.fixtures / f"{name}_v1.csv" for name in FIELDS}
        inputs = (*paths.values(), args.clientes_db, args.calendario_db)
        if args.database.exists() and any(args.database.samefile(path) for path in inputs):
            raise ValueError("o banco de saída deve ser diferente das entradas")
        payloads = {name: path.read_bytes() for name, path in paths.items()}
        result = carregar(args.database, payloads, args.clientes_db, args.calendario_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Crédito: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
