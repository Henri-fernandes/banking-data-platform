"""Confere o catálogo e o kit Gold nos snapshots SQLite locais."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import sys

from credito import PUBLICACAO
from customer_geography import digest


ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / "docs/catalogo-gold.md"
KIT = ROOT / "sql/databricks/016_gold_consultas.sql"
SNAPSHOTS = {
    "clientes": "customer_geography_scale_pilot",
    "produtos": "produtos_calendario",
    "contas": "contas",
    "movimentos": "movimentos",
    "credito": "credito",
    "eventos": "credito_eventos",
    "mercado": "mercado",
    "tesouraria": "tesouraria",
}
OBJECTS = {
    "gold.auxiliar.dm_data": "credito.dm_data",
    "gold.cadastro.dm_cliente": "temp.dm_cliente",
    "gold.cadastro.dm_produto": "produtos.silver_produto",
    "gold.contas.dm_conta": "temp.dm_conta",
    "gold.contas.conta_titular": "contas.silver_conta_titular",
    "gold.contas.ft_movimento": "movimentos.ft_movimento",
}
for domain, snapshot, entities in (
    ("credito", "credito", ("dm_modalidade", "ft_contrato", "ft_parcela", "ft_pagamento")),
    ("credito", "eventos", ("ft_garantia", "ft_renegociacao", "ft_cobranca")),
    ("mercado", "mercado", ("dm_serie", "ft_cambio", "ft_juros")),
    ("mercado", "tesouraria", ("dm_instrumento", "dm_carteira", "ft_posicao")),
):
    OBJECTS.update({f"gold.{domain}.{name}": f"{snapshot}.{name}" for name in entities})

QUERY_CHECKS = (
    ("contas", ("id_conta",), ("gold.contas.dm_conta",), {
        "qt_titulares": "gold.contas.conta_titular", "qt_movimentos": "gold.contas.ft_movimento",
    }),
    ("contratos", ("id_contrato",), ("gold.credito.ft_contrato",), {
        "qt_parcelas": "gold.credito.ft_parcela", "qt_pagamentos": "gold.credito.ft_pagamento",
        "qt_garantias": "gold.credito.ft_garantia", "qt_renegociacoes": "gold.credito.ft_renegociacao",
        "qt_cobrancas": "gold.credito.ft_cobranca",
    }),
    ("series", ("dt_referencia", "cd_serie"), ("gold.mercado.ft_cambio", "gold.mercado.ft_juros"), {}),
    ("posicoes", ("dt_posicao", "id_carteira", "id_instrumento"), ("gold.mercado.ft_posicao",), {}),
)
ALLOWED_SQL = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION, sqlite3.SQLITE_RECURSIVE}


def catalog_contract(body):
    entries = re.findall(r"(?m)^\| `(gold\.[\w.]+)` \| [^|\n]+ \| ([^|\n]+) \| (\d+) \|$", body)
    contract = {
        name: (tuple(re.findall(r"`([a-z][a-z0-9_]*)`", keys)), int(count))
        for name, keys, count in entries
    }
    if len(entries) != len(contract) or contract.keys() != OBJECTS.keys() or any(not keys for keys, _ in contract.values()):
        raise ValueError("objetos, chaves ou volumes do catálogo diferem do mapa local")
    return contract


def attach(db, artifacts):
    for alias, filename in SNAPSHOTS.items():
        path = artifacts / (filename + ".sqlite3")
        if not path.is_file():
            raise ValueError(f"snapshot ausente: {path.name}")
        db.execute(f"ATTACH DATABASE ? AS {alias}", (path.resolve().as_uri() + "?mode=ro",))
    db.execute(f"""
        CREATE TEMP VIEW dm_cliente AS
        SELECT customer_id AS id_cliente, customer_type AS tp_cliente, release_id AS id_publicacao
        FROM clientes.silver_customer_geography WHERE release_id = '{PUBLICACAO}'
    """)
    db.execute("""
        CREATE TEMP VIEW dm_conta AS
        SELECT c.id_conta, c.cd_produto, p.nm_produto
        FROM contas.silver_conta AS c
        LEFT JOIN produtos.silver_produto AS p
            ON p.cd_produto = c.cd_produto AND p.id_artefato = c.id_artefato_produto
    """)
    db.set_authorizer(lambda operation, *_: sqlite3.SQLITE_OK if operation in ALLOWED_SQL else sqlite3.SQLITE_DENY)


def check_grain(label, rows, keys, volume):
    identifiers = {tuple(row[key] for key in keys) for row in rows}
    if len(rows) != volume:
        raise ValueError(f"{label}: esperadas {volume} linhas, encontradas {len(rows)}")
    if len(identifiers) != volume or any(None in key for key in identifiers):
        raise ValueError(f"{label}: chave nula ou duplicada")


def check_queries(db, volumes, sql):
    results = {}
    statements = [s.strip() for s in re.sub(r"(?m)^--.*$", "", sql).split(";") if s.strip()]
    for statement, (label, keys, bases, sums) in zip(statements, QUERY_CHECKS, strict=True):
        adapted = re.sub(r"\bgold\.[\w.]+", lambda match: OBJECTS[match[0]], statement)
        rows = db.execute(adapted).fetchall()
        check_grain(label, rows, keys, sum(volumes[name] for name in bases))
        for column, source in sums.items():
            if sum(row[column] for row in rows) != volumes[source]:
                raise ValueError(f"{label}: soma de {column} diverge de {source}")
        if label == "series":
            units = dict(db.execute("SELECT cd_serie, cd_unidade FROM mercado.dm_serie"))
            if any(row["cd_unidade"] != units.get(row["cd_serie"]) for row in rows):
                raise ValueError("series: unidade divergente do catálogo de séries")
        if label == "posicoes" and any(None in (row["vl_cambio_compra"], row["vl_cambio_venda"]) for row in rows):
            raise ValueError("posicoes: cotação ausente no lote de referência")
        results[label] = len(rows)
    return results


def run(artifacts):
    contracts = catalog_contract(CATALOG.read_text(encoding="utf-8"))
    kit = KIT.read_bytes()
    volumes = {}
    with closing(sqlite3.connect(":memory:", uri=True)) as db:
        db.row_factory = sqlite3.Row
        attach(db, artifacts)
        for name, (keys, volume) in contracts.items():
            rows = db.execute(f"SELECT {', '.join(keys)} FROM {OBJECTS[name]}").fetchall()
            check_grain(name, rows, keys, volume)
            volumes[name] = len(rows)
        queries = check_queries(db, volumes, kit.decode("utf-8"))
    return {"objetos": volumes, "consultas": queries, "sql_sha256": digest(kit)}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", type=Path, default=ROOT / "artifacts")
    args = parser.parse_args(argv)
    try:
        report = run(args.artifacts)
    except (OSError, ValueError, KeyError, IndexError, TypeError, sqlite3.Error) as exc:
        print(f"Gold: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
