"""Gera o primeiro lote local e imutável de produtos e calendário."""
import argparse
import csv
from contextlib import closing
from datetime import date, timedelta
import io
import json
from pathlib import Path
import re
import sqlite3
import sys

from customer_geography import canonical, digest, schema


ROOT = Path(__file__).resolve().parents[1]
DDL = ROOT / "sql/local/003_produtos_calendario.sql"
CSV = ROOT / "fixtures/produtos/v1.csv"
DATABASE = ROOT / "artifacts/produtos_calendario.sqlite3"
SOURCE = "synthetic.produto.v1"
APP_ID = 1111773260
FIELDS = ("cd_produto", "nm_produto", "cd_categoria")


def produtos(payload):
    reader = csv.reader(io.StringIO(payload.decode("utf-8"), newline=""), strict=True)
    if tuple(next(reader, ())) != FIELDS:
        raise ValueError("cabecalho de produtos invalido")
    rows = {}
    for fields in reader:
        if len(fields) != len(FIELDS):
            raise ValueError("registro de produto com quantidade de campos invalida")
        code, name, category = (value.strip() for value in fields)
        if not re.fullmatch(r"[A-Z][A-Z0-9_]*", code) or not name or not category:
            raise ValueError("codigo, nome ou categoria invalidos")
        if code in rows:
            raise ValueError(f"codigo de produto duplicado: {code}")
        rows[code] = (code, name, category)
    if not rows:
        raise ValueError("cadastro de produtos vazio")
    return list(rows.values())


def calendario():
    start, end = date(2026, 1, 1), date(2026, 3, 31)
    day = start
    while day <= end:
        tomorrow = day + timedelta(days=1)
        yield (day.isoformat(), day.year, day.month, day.day, int(day.month != tomorrow.month))
        day = tomorrow


def carregar(database, payload):
    rows = produtos(payload)
    dates = list(calendario())
    sha256 = digest(payload)
    artifact = digest(canonical([SOURCE, sha256]).encode("utf-8"))
    expected = {
        "raw_artefato": [(artifact, SOURCE, sha256, len(payload), payload)],
        "bronze_produto": [(artifact, *row) for row in rows],
        "silver_produto": [(*row, artifact) for row in rows],
        "dm_data": dates,
    }
    ddl = DDL.read_text(encoding="utf-8")
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.executescript(ddl)
        expected_schema = schema(reference)
    database.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(database, isolation_level=None)) as con, con:
        con.execute("PRAGMA foreign_keys=ON")
        con.execute("BEGIN IMMEDIATE")
        app_id = con.execute("PRAGMA application_id").fetchone()[0]
        version = con.execute("PRAGMA user_version").fetchone()[0]
        existing = schema(con)
        if not existing and app_id == version == 0:
            for statement in ddl.split(";"):
                if statement.strip():
                    con.execute(statement)
            con.execute(f"PRAGMA application_id={APP_ID}")
            con.execute("PRAGMA user_version=1")
            for table, values in expected.items():
                marks = ", ".join("?" for _ in values[0])
                con.executemany(f"INSERT INTO {table} VALUES ({marks})", values)
            mode = "carga"
        elif app_id == APP_ID and version == 1 and existing == expected_schema:
            for table, values in expected.items():
                actual = con.execute(f"SELECT * FROM {table}").fetchall()
                if sorted(actual) != sorted(values):
                    raise ValueError(f"conteudo divergente em {table}; use outro banco para outro lote")
            mode = "replay"
        else:
            raise ValueError("banco de outro layout ou versao")
    return {"modo": mode, "id_artefato": artifact, "hash_sha256": sha256,
            "produtos": len(rows), "datas": len(dates), "fins_de_mes": sum(row[-1] for row in dates)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--csv", type=Path, default=CSV)
    args = parser.parse_args(argv)
    try:
        if args.database.exists() and args.database.samefile(args.csv):
            raise ValueError("CSV e banco devem ser arquivos diferentes")
        report = carregar(args.database, args.csv.read_bytes())
    except (OSError, ValueError, csv.Error, sqlite3.Error) as exc:
        print(f"Produtos e calendario: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
