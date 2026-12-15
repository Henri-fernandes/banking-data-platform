"""Publica o lote sintético local de contas e titulares."""
import argparse
import csv
from contextlib import closing
import io
import json
from pathlib import Path
import re
import sqlite3
import sys

from customer_geography import canonical, digest, schema
from databricks_customer_geography import open_snapshot
import produtos_calendario as produtos


ROOT = Path(__file__).resolve().parents[1]
ARTIFACTS = ROOT / "artifacts"
FIXTURES = ROOT / "fixtures/contas"
DDL = ROOT / "sql/local/004_contas.sql"
APP_ID = 1111773261
REFERENCE = "2026-03-31"


def ler_csv(payload, columns, key_size):
    reader = csv.reader(io.StringIO(payload.decode("utf-8"), newline=""), strict=True)
    if tuple(next(reader, ())) != columns:
        raise ValueError("cabecalho invalido: " + ", ".join(columns))
    rows, keys = [], set()
    for line, values in enumerate(reader, 2):
        row = tuple(value.strip() for value in values)
        if len(row) != len(columns) or any(not re.fullmatch(r"[A-Z0-9_-]+", value) for value in row):
            raise ValueError(f"campos invalidos na linha {line}")
        key = row[:key_size]
        if key in keys:
            raise ValueError(f"chave duplicada na linha {line}: {key}")
        keys.add(key)
        rows.append(row)
    if not rows:
        raise ValueError("arquivo sem registros")
    return rows


def artefato(source, payload):
    sha256 = digest(payload)
    identity = digest(canonical([source, sha256]).encode("utf-8"))
    return identity, source, sha256, len(payload), payload


def referencia_produtos(path):
    source = artefato(produtos.SOURCE, produtos.CSV.read_bytes())
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        stored = db.execute("SELECT * FROM raw_artefato").fetchall()
        silver = db.execute("SELECT * FROM silver_produto").fetchall()
    expected = [(*row, source[0]) for row in produtos.produtos(source[-1])]
    if stored != [source] or sorted(silver) != sorted(expected):
        raise ValueError("referencia de produtos difere do lote v1")
    return {row[0]: row[-1] for row in silver}


def referencia_clientes(path):
    with closing(open_snapshot(path)) as db:
        releases = db.execute(
            "SELECT release_id FROM dataset_release WHERE reference_date=? ORDER BY revision DESC LIMIT 1",
            (REFERENCE,),
        ).fetchall()
        if not releases:
            raise ValueError("publicacao de clientes ausente para " + REFERENCE)
        publication = releases[0][0]
        customers = {row[0] for row in db.execute(
            "SELECT customer_id FROM silver_customer_geography WHERE release_id=?", (publication,)
        )}
    return publication, customers


def carregar(database, contas_csv, titulares_csv, produtos_db, clientes_db):
    contas = ler_csv(contas_csv, ("id_conta", "cd_produto"), 1)
    titulares = ler_csv(titulares_csv, ("id_conta", "id_cliente"), 2)
    catalog = referencia_produtos(produtos_db)
    publication, customers = referencia_clientes(clientes_db)
    accounts = {row[0] for row in contas}
    linked_accounts = {row[0] for row in titulares}
    if unknown := {product for _, product in contas} - catalog.keys():
        raise ValueError(f"produto desconhecido: {sorted(unknown)}")
    if unknown := linked_accounts - accounts:
        raise ValueError(f"conta desconhecida no vinculo: {sorted(unknown)}")
    if missing := accounts - linked_accounts:
        raise ValueError(f"conta sem titular: {sorted(missing)}")
    if unknown := {customer for _, customer in titulares} - customers:
        raise ValueError(f"cliente desconhecido: {sorted(unknown)}")

    raw_contas = artefato("synthetic.conta.v1", contas_csv)
    raw_titulares = artefato("synthetic.conta_titular.v1", titulares_csv)
    data = {
        "raw_artefato": [raw_contas, raw_titulares],
        "bronze_conta": [(raw_contas[0], *row) for row in contas],
        "bronze_conta_titular": [(raw_titulares[0], *row) for row in titulares],
        "silver_conta": [(account, product, catalog[product], raw_contas[0]) for account, product in contas],
        "silver_conta_titular": [(*row, publication, raw_titulares[0]) for row in titulares],
    }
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
            for table, rows in data.items():
                parameters = ", ".join("?" for _ in rows[0])
                db.executemany(f"INSERT INTO {table} VALUES ({parameters})", rows)
            mode = "carga"
        elif stamp == (APP_ID, 1) and existing == expected_schema:
            for table, rows in data.items():
                if sorted(db.execute(f"SELECT * FROM {table}").fetchall()) != sorted(rows):
                    raise ValueError(f"conteudo divergente em {table}; use outro banco para outro lote")
            mode = "replay"
        else:
            raise ValueError("banco de outro layout ou versao")
    return {"modo": mode, "dt_referencia": REFERENCE, "id_publicacao_cliente": publication,
            "contas": len(contas), "vinculos": len(titulares), "originais": len(data["raw_artefato"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=ARTIFACTS / "contas.sqlite3")
    parser.add_argument("--contas", type=Path, default=FIXTURES / "conta_v1.csv")
    parser.add_argument("--titulares", type=Path, default=FIXTURES / "titular_v1.csv")
    parser.add_argument("--produtos-db", type=Path, default=produtos.DATABASE)
    parser.add_argument("--clientes-db", type=Path, default=ARTIFACTS / "customer_geography_scale_pilot.sqlite3")
    args = parser.parse_args()
    try:
        inputs = (args.contas, args.titulares, args.produtos_db, args.clientes_db)
        if args.database.exists() and any(args.database.samefile(path) for path in inputs):
            raise ValueError("o banco de saida deve ser diferente das entradas")
        report = carregar(args.database, args.contas.read_bytes(), args.titulares.read_bytes(),
                          args.produtos_db, args.clientes_db)
    except (OSError, ValueError, csv.Error, sqlite3.Error) as error:
        print(f"Contas e titularidade: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
