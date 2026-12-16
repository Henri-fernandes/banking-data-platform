"""Prepara a publicação V1 de movimentos no Databricks Free."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import re
import sqlite3
import sys

from customer_contract import write_report
from customer_geography import canonical, digest, schema
from databricks_customer_fixture import merge_rows, normalize_view
from databricks_layer_domain import Client
import movimentos as local


DDL = local.ROOT / "sql/databricks/015_movimentos.sql"
PLAN = local.ARTIFACTS / "databricks_movimentos_plan.json"
REPORT = local.ARTIFACTS / "databricks_movimentos_report.json"
RAW = "raw.ingestao.movimento"
BRONZE = "bronze.contas.movimento"
SILVER = "silver.contas.movimento"
GOLD = "gold.contas.ft_movimento"
MARKER = "bdp.movimentos.version"
SCHEMAS = {
    "raw.ingestao": None,
    "bronze.contas": "Movimentos de conta na camada Bronze",
    "silver.contas": "Movimentos de conta na camada Silver",
    "gold.contas": None,
}
LAYOUT = {
    RAW: ("raw_artefato", dict(id_artefato="STRING", cd_fonte="STRING", hash_sha256="STRING",
                               qt_bytes="LONG", conteudo="BINARY"), ("id_artefato",)),
    BRONZE: ("bronze_movimento", dict(id_artefato="STRING", nr_registro="LONG", id_movimento="STRING",
                                     id_conta="STRING", dt_movimento="STRING", vl_movimento="STRING",
                                     cd_moeda="STRING"), ("id_artefato", "nr_registro")),
    SILVER: ("silver_movimento", dict(id_movimento="STRING", id_conta="STRING", dt_movimento="DATE",
                                     vl_movimento="DECIMAL", cd_moeda="STRING", id_artefato="STRING",
                                     nr_registro="LONG"), ("id_movimento",)),
}
LAYOUT[GOLD] = ("ft_movimento", LAYOUT[SILVER][1], ("id_movimento",))
CASTS = {
    "LONG": "CAST(:value AS BIGINT)", "DATE": "CAST(:value AS DATE)",
    "DECIMAL": "CAST(:value AS DECIMAL(18,2))", "BINARY": "unhex(:value)",
}


class MergePlan:
    def __init__(self):
        self.steps = []

    def sql(self, statement, values):
        self.steps.append({"statement": statement, "parameters": values})


def read_ddl():
    body = re.sub(r"(?m)^--.*$", "", DDL.read_text(encoding="utf-8"))
    statements = [s.strip() for s in body.split(";") if s.strip()]
    targets = {name: "SCHEMA" for name, comment in SCHEMAS.items() if comment}
    targets.update({name: "VIEW" if name == GOLD else "TABLE" for name in LAYOUT})
    for (name, kind), statement in zip(targets.items(), statements, strict=True):
        if not re.match(rf"CREATE {kind} {re.escape(name)}\s", statement):
            raise ValueError(f"DDL fora do escopo de {name}")
    return dict(zip(targets, statements))


def build_plan():
    payload = local.CSV.read_bytes()
    raw = local.artefato(local.SOURCE, payload)
    bronze, silver = local.ler_movimentos(payload, raw[0])
    local.conferir_referencias(silver, local.CONTAS_DB, local.CALENDARIO_DB)
    contas = sorted({row[1] for row in silver})
    datas = sorted({row[2] for row in silver})
    conjuntos = {RAW: [raw], BRONZE: bronze, SILVER: silver, GOLD: silver}
    if len(silver) != 12 or set(contas) != local.CONTAS or set(datas) != local.DATAS:
        raise ValueError("o plano requer o lote V1 de 12 movimentos, 3 contas e 4 datas")
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.executescript(local.DDL.read_text(encoding="utf-8"))
        signature = schema(reference)
    with closing(sqlite3.connect(local.DATABASE.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (schema(db) != signature or db.execute("PRAGMA application_id").fetchone() != (local.APP_ID,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)
                or db.execute("PRAGMA foreign_key_check").fetchall()):
            raise ValueError("banco SQLite fora do contrato de movimentos V1")
        for name, (table, fields, _) in LAYOUT.items():
            found = db.execute(f"SELECT {', '.join(fields)} FROM {table}").fetchall()
            if sorted(found) != sorted(conjuntos[name]):
                raise ValueError(f"snapshot e CSV divergem em {table}")

    expected, merges = {}, {}
    for name, (_, fields, keys) in LAYOUT.items():
        expected[name] = [
            dict(zip(fields, (v.hex().upper() if isinstance(v, bytes) else str(v) for v in row), strict=True))
            for row in conjuntos[name]
        ]
        if name != GOLD:
            recorder = MergePlan()
            expressions = {field: CASTS[kind] for field, kind in fields.items() if kind in CASTS}
            merge_rows(recorder, name, expected[name], expressions, keys)
            merges[name], = recorder.steps

    plan = dict(
        pipeline_id="databricks.movimentos.v1",
        ddl=read_ddl(), expected=expected, merges=merges, contas=contas, datas=datas,
        dependencies={path.name: digest(path.read_bytes()) for path in (
            Path(__file__), DDL, local.DDL, local.CSV, Path(local.__file__),
            local.ROOT / "scripts/databricks_customer_fixture.py", local.ROOT / "scripts/databricks_layer_domain.py",
        )},
    )
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def check_namespace(client, kind, name, comment=None):
    meta = client.lookup(kind, name)
    if meta is not None:
        full_name = meta.get("full_name") or meta.get("name")
        if full_name != name or meta.get("owner") != client.user or (comment and meta.get("comment") != comment):
            raise ValueError(f"identidade divergente em {name}")
    return meta is not None


def check_object(client, plan, name):
    meta = client.lookup("tables", name)
    if meta is None:
        return False
    fields = LAYOUT[name][1]
    columns = meta.get("columns", [])
    if (meta.get("full_name") != name or meta.get("owner") != client.user
            or list(fields.items()) != [(c.get("name"), c.get("type_name")) for c in columns]):
        raise ValueError(f"identidade ou assinatura divergente em {name}")
    for column in columns:
        if column.get("type_name") == "DECIMAL" and column.get("type_text", "").lower() != "decimal(18,2)":
            raise ValueError(f"precisão decimal divergente em {name}")
    if name == GOLD:
        expected = plan["ddl"][name].split("\nAS\n", 1)[1]
        if (meta.get("table_type") != "VIEW"
                or normalize_view(meta.get("view_definition") or "", "gold") != normalize_view(expected, "gold")):
            raise ValueError(f"definição divergente em {name}")
    elif (meta.get("table_type") != "MANAGED" or meta.get("data_source_format") != "DELTA"
            or meta.get("properties", {}).get(MARKER) != "1"
            or any(c.get("nullable") is not False for c in columns)):
        raise ValueError(f"formato ou marca de versão divergente em {name}")
    return True


def check_rows(client, plan, name):
    _, fields, keys = LAYOUT[name]
    projection = ", ".join(
        f"hex({field}) AS {field}" if kind == "BINARY" else
        f"CAST({field} AS STRING) AS {field}" if kind in ("DATE", "DECIMAL", "LONG") else field
        for field, kind in fields.items()
    )
    actual = client.sql(f"SELECT {projection} FROM {name} ORDER BY {', '.join(keys)}")
    expected = plan["expected"][name]
    if not actual and name != GOLD:
        return False
    if sorted(map(canonical, actual)) != sorted(map(canonical, expected)):
        raise ValueError(f"conteúdo divergente em {name}")
    return True


def check_references(client, plan):
    for key, table, column in (
        ("contas", "gold.contas.dm_conta", "id_conta"),
        ("datas", "gold.auxiliar.dm_data", "dt_data"),
    ):
        values = {f"ref{i}": value for i, value in enumerate(plan[key])}
        params = ", ".join(f":{name}" for name in values)
        actual = client.sql(
            f"SELECT CAST({column} AS STRING) AS referencia FROM {table} "
            f"WHERE CAST({column} AS STRING) IN ({params}) ORDER BY {column}", values,
        )
        if actual != [{"referencia": value} for value in plan[key]]:
            raise ValueError(f"referências remotas divergentes: {key}")


def publish(client, plan, *, read_only=False):
    for catalog in ("raw", "bronze", "silver", "gold"):
        if not check_namespace(client, "catalogs", catalog):
            raise ValueError(f"catálogo ausente: {catalog}")
    present_schemas = {}
    for name, comment in SCHEMAS.items():
        present_schemas[name] = check_namespace(client, "schemas", name, comment)
        if comment is None and not present_schemas[name]:
            raise ValueError(f"schema de referência ausente: {name}")
    present = {name: present_schemas[name.rsplit(".", 1)[0]] and check_object(client, plan, name) for name in LAYOUT}
    complete = {name: present[name] and check_rows(client, plan, name) for name in LAYOUT}
    if present[GOLD] and not all(complete.values()):
        raise ValueError("fato publicado com base incompleta")
    check_references(client, plan)
    if read_only:
        if not all(complete.values()):
            raise ValueError("a conferência em leitura exige o lote completo")
        return []
    changed = []
    for name, exists in present_schemas.items():
        if not exists:
            client.sql(plan["ddl"][name])
            if not check_namespace(client, "schemas", name, SCHEMAS[name]):
                raise ValueError(f"schema criado sem confirmação: {name}")
            changed.append(name)
    for name, exists in present.items():
        if not exists:
            client.sql(plan["ddl"][name])
            if not check_object(client, plan, name):
                raise ValueError(f"objeto criado sem confirmação: {name}")
            changed.append(name)
        if name in plan["merges"] and not complete[name]:
            merge = plan["merges"][name]
            client.sql(merge["statement"], merge["parameters"])
            changed.append(name + " (carga)")
        if not complete[name] and not check_rows(client, plan, name):
            raise ValueError(f"carga sem confirmação: {name}")
    return changed


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--cli", default="databricks")
    for option in ("profile", "host", "warehouse", "expected-plan-sha256"):
        parser.add_argument("--" + option)
    args = parser.parse_args(argv)
    if args.execute and not all((args.profile, args.host, args.warehouse, args.expected_plan_sha256)):
        parser.error("--execute exige perfil, host, warehouse e --expected-plan-sha256")
    client = None
    report = {}
    rc = 1
    try:
        plan = build_plan()
        if not args.execute:
            write_report(PLAN, plan)
            print(json.dumps({"modo": "plano_local", "plan_sha256": plan["plan_sha256"], "movimentos": 12}))
            return 0
        if args.expected_plan_sha256 != plan["plan_sha256"]:
            raise ValueError("o plano revisado diverge dos arquivos atuais")
        report["plan_sha256"] = plan["plan_sha256"]
        client = Client(args.cli, args.profile, args.warehouse, args.host)
        client.preflight()
        report["warehouse_initial"] = client.initial_state
        report["publication"] = publish(client, plan)
        report["replay"] = publish(client, plan, read_only=True)
        report["rows"] = {name: len(rows) for name, rows in plan["expected"].items()}
        rc = 0
    except (OSError, ValueError, KeyError, RuntimeError, sqlite3.Error) as exc:
        print(f"Movimentos Databricks: {exc}", file=sys.stderr)
        report["error_type"] = type(exc).__name__
    finally:
        if client is not None:
            try:
                report["warehouse_final"] = client.stop_if_started()
            except (OSError, ValueError, KeyError, RuntimeError) as exc:
                report["warehouse_final"] = "unconfirmed"
                print(f"Movimentos Databricks: {exc}", file=sys.stderr)
                rc = 1
            report["return_code"] = rc
            try:
                write_report(REPORT, {**report, "statement_ids": client.statements})
            except OSError:
                print("Relatório da execução indisponível", file=sys.stderr)
                rc = 1
            print(json.dumps(report))
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
