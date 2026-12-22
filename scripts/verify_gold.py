"""Confere o catálogo e o kit Gold nos snapshots SQLite locais."""

import argparse
from collections import Counter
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
PARCEL_COUNTS = {"qt_pagamentos", "qt_cobrancas"}
SILVER_REFERENCES = {
    "silver.credito.tipo_garantia": "eventos.silver_tipo_garantia",
    "silver.mercado.operacao": "tesouraria.silver_operacao",
}
RELATIONSHIPS = (
    ("gold.contas.dm_conta", "gold.cadastro.dm_produto", ("cd_produto", "id_artefato_produto"), ("cd_produto", "id_artefato")),
    ("gold.contas.conta_titular", "gold.contas.dm_conta", ("id_conta",), ("id_conta",)),
    ("gold.contas.conta_titular", "gold.cadastro.dm_cliente", ("id_cliente", "id_publicacao_cliente"), ("id_cliente", "id_publicacao")),
    ("gold.contas.ft_movimento", "gold.contas.dm_conta", ("id_conta",), ("id_conta",)),
    ("gold.credito.ft_contrato", "gold.cadastro.dm_cliente", ("id_cliente", "id_publicacao_cliente"), ("id_cliente", "id_publicacao")),
    ("gold.credito.ft_contrato", "gold.credito.dm_modalidade", ("cd_modalidade",), ("cd_modalidade",)),
    ("gold.credito.ft_parcela", "gold.credito.ft_contrato", ("id_contrato", "cd_moeda"), ("id_contrato", "cd_moeda")),
    ("gold.credito.ft_pagamento", "gold.credito.ft_parcela", ("id_parcela", "cd_moeda"), ("id_parcela", "cd_moeda")),
    ("gold.credito.ft_garantia", "gold.credito.ft_contrato", ("id_contrato", "cd_moeda"), ("id_contrato", "cd_moeda")),
    ("gold.credito.ft_garantia", "silver.credito.tipo_garantia", ("cd_tipo_garantia",), ("cd_tipo_garantia",)),
    ("gold.credito.ft_renegociacao", "gold.credito.ft_contrato", ("id_contrato",), ("id_contrato",)),
    ("gold.credito.ft_cobranca", "gold.credito.ft_parcela", ("id_parcela",), ("id_parcela",)),
    ("gold.mercado.ft_cambio", "gold.mercado.dm_serie", ("cd_serie",), ("cd_serie",)),
    ("gold.mercado.ft_juros", "gold.mercado.dm_serie", ("cd_serie",), ("cd_serie",)),
    ("silver.mercado.operacao", "gold.mercado.dm_carteira", ("id_carteira",), ("id_carteira",)),
    ("silver.mercado.operacao", "gold.mercado.dm_instrumento", ("id_instrumento", "cd_moeda"), ("id_instrumento", "cd_moeda")),
    ("gold.mercado.ft_posicao", "gold.mercado.dm_carteira", ("id_carteira",), ("id_carteira",)),
    ("gold.mercado.ft_posicao", "gold.mercado.dm_instrumento", ("id_instrumento",), ("id_instrumento",)),
)
CALENDAR_REFERENCES = (
    ("gold.contas.ft_movimento", "dt_movimento"),
    ("gold.credito.ft_contrato", "dt_contrato"),
    ("gold.credito.ft_parcela", "dt_vencimento"),
    ("gold.credito.ft_pagamento", "dt_pagamento"),
    ("gold.credito.ft_garantia", "dt_registro"),
    ("gold.credito.ft_renegociacao", "dt_renegociacao"),
    ("gold.credito.ft_cobranca", "dt_cobranca"),
    ("gold.mercado.ft_cambio", "dt_referencia"),
    ("gold.mercado.ft_juros", "dt_referencia"),
    ("silver.mercado.operacao", "dt_operacao"),
    ("gold.mercado.ft_posicao", "dt_posicao"),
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
        SELECT customer_id AS id_cliente, customer_type AS tp_cliente, state_id AS cd_uf,
               state_code AS sg_uf, state_name AS nm_uf, region_id AS cd_regiao,
               region_name AS nm_regiao, release_id AS id_publicacao, reference_date AS dt_referencia,
               revision AS nr_revisao, customer_artifact_id AS id_artefato_cliente,
               state_artifact_id AS id_artefato_uf
        FROM clientes.silver_customer_geography WHERE release_id = '{PUBLICACAO}'
    """)
    db.execute("""
        CREATE TEMP VIEW dm_conta AS
        SELECT c.id_conta, c.cd_produto, p.nm_produto, p.cd_categoria, c.id_artefato, c.id_artefato_produto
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


def check_relationships(db):
    sources = {**OBJECTS, **SILVER_REFERENCES}
    dates = tuple((name, "gold.auxiliar.dm_data", (field,), ("dt_data",))
                  for name, field in CALENDAR_REFERENCES)
    results = {}
    for child, parent, child_keys, parent_keys in RELATIONSHIPS + dates:
        match = " AND ".join(f"p.{pk} = c.{ck}" for ck, pk in zip(child_keys, parent_keys, strict=True))
        count, missing = db.execute(f"""
            SELECT COUNT(*), COUNT(*) FILTER (
                WHERE NOT EXISTS (SELECT 1 FROM {sources[parent]} AS p WHERE {match})
            )
            FROM {sources[child]} AS c
        """).fetchone()
        label = f"{child} -> {parent}"
        if missing:
            raise ValueError(f"{label}: {missing} registro(s) sem referência em {', '.join(child_keys)}")
        results[label] = count
    return results


def check_counts(db, label, rows, key, counts):
    for column, source in counts.items():
        route = f"SELECT {key} FROM {OBJECTS[source]}"
        if column in PARCEL_COUNTS:
            route = f"""
                SELECT p.id_contrato FROM {OBJECTS[source]} AS e
                JOIN {OBJECTS["gold.credito.ft_parcela"]} AS p USING (id_parcela)
            """
        expected = Counter(value for value, in db.execute(route))
        for row in rows:
            identifier = row[key]
            if row[column] != expected.pop(identifier, 0):
                raise ValueError(f"{label}: {column} diverge para {identifier}")
        if expected:
            raise ValueError(f"{label}: {column} tem registros fora do resultado")


def check_quotes(db, rows):
    rates = {(day, series): value for day, series, value in db.execute(
        "SELECT dt_referencia, cd_serie, vl_observado FROM mercado.ft_cambio WHERE cd_serie IN (10813, 1)"
    )}
    for row in rows:
        day = row["dt_posicao"]
        for column, series in (("vl_cambio_compra", 10813), ("vl_cambio_venda", 1)):
            expected = rates.get((day, series))
            if expected is None or row[column] != expected:
                raise ValueError(f"posicoes: {column} ausente ou divergente em {day}")


def kit_statements(sql, sources):
    statements = [s.strip() for s in re.sub(r"(?m)^--.*$", "", sql).split(";") if s.strip()]
    for statement in statements:
        yield re.sub(r"\bgold\.[\w.]+", lambda match: sources[match[0]], statement)


def check_queries(db, volumes, sql):
    results = {}
    for statement, (label, keys, bases, counts) in zip(kit_statements(sql, OBJECTS), QUERY_CHECKS, strict=True):
        rows = db.execute(statement).fetchall()
        check_grain(label, rows, keys, sum(volumes[name] for name in bases))
        expected_keys = {
            tuple(row)
            for name in bases
            for row in db.execute(f"SELECT {', '.join(keys)} FROM {OBJECTS[name]}")
        }
        if {tuple(row[key] for key in keys) for row in rows} != expected_keys:
            raise ValueError(f"{label}: chaves do resultado divergem das bases")
        if counts:
            check_counts(db, label, rows, keys[0], counts)
        if label == "series":
            units = dict(db.execute("SELECT cd_serie, cd_unidade FROM mercado.dm_serie"))
            if any(row["cd_unidade"] != units.get(row["cd_serie"]) for row in rows):
                raise ValueError("series: unidade divergente do catálogo de séries")
        if label == "posicoes":
            check_quotes(db, rows)
        results[label] = len(rows)
    return results


def check_snapshot(db, contracts):
    kit = KIT.read_bytes()
    volumes = {}
    for name, (keys, volume) in contracts.items():
        rows = db.execute(f"SELECT {', '.join(keys)} FROM {OBJECTS[name]}").fetchall()
        check_grain(name, rows, keys, volume)
        volumes[name] = len(rows)
    relationships = check_relationships(db)
    queries = check_queries(db, volumes, kit.decode("utf-8"))
    return {"objetos": volumes, "relacionamentos": relationships, "consultas": queries, "sql_sha256": digest(kit)}


def run(artifacts):
    contracts = catalog_contract(CATALOG.read_text(encoding="utf-8"))
    with closing(sqlite3.connect(":memory:", uri=True)) as db:
        db.row_factory = sqlite3.Row
        attach(db, artifacts)
        return check_snapshot(db, contracts)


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
