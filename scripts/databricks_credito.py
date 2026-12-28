"""Prepara e publica em conjunto as bases sintéticas de crédito."""

import argparse
from contextlib import closing
import json
import sqlite3
import sys

from customer_contract import write_report
from customer_geography import canonical, digest, schema
from databricks_customer_fixture import merge_rows, normalize_view
from databricks_movimentos import CASTS, Client, MergePlan, check_namespace
import credito


RAW = "raw.ingestao.credito"
CALENDAR = "gold.auxiliar.dm_data"
MARKER = "bdp.credito.version"
SCHEMAS = {f"{layer}.credito": f"Banking Data Platform: credito {layer}" for layer in ("bronze", "silver", "gold")}
PLAN = credito.ARTIFACTS / "databricks_credito_plan.json"
REPORT = credito.ARTIFACTS / "databricks_credito_report.json"
TYPES = {
    "STRING": "STRING", "LONG": "BIGINT", "DECIMAL": "DECIMAL(18,2)", "DATE": "DATE", "BINARY": "BINARY",
}
LINEAGE = {"id_artefato": "STRING", "nr_registro": "LONG"}
APPEND_CALENDAR = f"""
MERGE INTO {CALENDAR} AS t
USING (
    SELECT dt_data, year(dt_data) AS nr_ano, month(dt_data) AS nr_mes,
           day(dt_data) AS nr_dia, CASE WHEN dt_data = last_day(dt_data) THEN 1 ELSE 0 END AS fl_fim_mes
    FROM (SELECT explode(sequence(DATE '2026-04-01', DATE '2026-06-30', INTERVAL 1 DAY)) AS dt_data)
) AS s
ON t.dt_data = s.dt_data
WHEN NOT MATCHED THEN INSERT (dt_data, nr_ano, nr_mes, nr_dia, fl_fim_mes)
VALUES (s.dt_data, s.nr_ano, s.nr_mes, s.nr_dia, s.fl_fim_mes)
""".strip()


def silver_type(field):
    if field.startswith("dt_"):
        return "DATE"
    if field.startswith("vl_"):
        return "DECIMAL"
    return "LONG" if field == "nr_parcela" else "STRING"


def layout(fields_by_entity=credito.FIELDS, views_by_entity=credito.VIEWS, *, raw=RAW, raw_local="raw_credito",
           domain="credito", keys_by_entity=None, field_type=silver_type):
    tables = {
        raw: (raw_local, dict(id_artefato="STRING", cd_fonte="STRING", hash_sha256="STRING",
                                 qt_bytes="LONG", conteudo="BINARY"), ("id_artefato",)),
    }
    for name, fields in fields_by_entity.items():
        tables[f"bronze.{domain}.{name}"] = (
            f"bronze_{name}", {**LINEAGE, **dict.fromkeys(fields, "STRING")}, tuple(LINEAGE),
        )
        silver = {field: field_type(field) for field in fields}
        if name == "contrato":
            silver["id_publicacao_cliente"] = "STRING"
        silver.update(LINEAGE)
        keys = (keys_by_entity or {}).get(name, (fields[0],))
        tables[f"silver.{domain}.{name}"] = (f"silver_{name}", silver, keys)
    views = {
        f"gold.{domain}.{view}": (view, *tables[f"silver.{domain}.{name}"][1:])
        for name, view in views_by_entity.items()
    }
    return tables, views


def calendar_signature(rows):
    return "|".join(":".join(map(str, row)) for row in sorted(rows))


def verify_snapshot(local, database, ddl_path, app_id):
    with closing(sqlite3.connect(":memory:")) as reference:
        reference.executescript(ddl_path.read_text(encoding="utf-8"))
        contract = schema(reference)
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        if (schema(db) != contract or db.execute("PRAGMA application_id").fetchone() != (app_id,)
                or db.execute("PRAGMA user_version").fetchone() != (1,)
                or db.execute("PRAGMA foreign_key_check").fetchone()):
            raise ValueError("snapshot de crédito fora do contrato")
        for table, rows in local.items():
            if sorted(db.execute(f"SELECT * FROM {table}").fetchall()) != sorted(rows):
                raise ValueError(f"snapshot diverge das fontes: {table}")


def plan_objects(local, tables, views, views_by_entity, marker, *, decimal=TYPES["DECIMAL"]):
    shapes = {**tables, **views}
    expected, ddl, merges, selects = {}, {}, {}, {}
    for target, (name, fields, keys) in shapes.items():
        expected[target] = [
            dict(zip(fields, (value.hex().upper() if isinstance(value, bytes) else str(value) for value in row),
                     strict=True))
            for row in local[name]
        ]
        if target in views:
            source = next(entity for entity, view in views_by_entity.items() if view == name)
            _, domain, _ = target.split(".")
            selects[target] = f"SELECT {', '.join(fields)} FROM silver.{domain}.{source}"
            ddl[target] = f"CREATE VIEW {target} AS\n{selects[target]}"
        else:
            columns = ", ".join(f"{field} {decimal if kind == 'DECIMAL' else TYPES[kind]} NOT NULL"
                                for field, kind in fields.items())
            ddl[target] = f"CREATE TABLE {target} ({columns}) USING DELTA TBLPROPERTIES ('{marker}' = '1')"
            recorder = MergePlan()
            merge_rows(recorder, target, expected[target],
                       {field: f"CAST(:value AS {decimal})" if kind == "DECIMAL" else CASTS[kind]
                        for field, kind in fields.items() if kind in CASTS}, keys)
            merges[target], = recorder.steps
    return dict(shapes=shapes, expected=expected, ddl=ddl, merges=merges, views=selects)


def build_plan():
    payloads = {name: (credito.FIXTURES / f"{name}_v1.csv").read_bytes() for name in credito.FIELDS}
    local = credito.preparar(payloads, credito.CLIENTES_DB, credito.PRODUTOS_DB)
    local.update({view: local[f"silver_{name}"] for name, view in credito.VIEWS.items()})
    verify_snapshot(local, credito.DATABASE, credito.DDL, credito.APP_ID)
    if ([len(local[name]) for name in credito.VIEWS.values()] != [2, 6, 18, 12]
            or len(local["raw_credito"]) != 4 or len(local["dm_data"]) != 181):
        raise ValueError("volume diferente do lote aprovado")
    clients = sorted({row[1] for row in local["ft_contrato"]})
    if clients != [f"DEMO-{i:03d}" for i in range(1, 7)]:
        raise ValueError("clientes diferentes do lote aprovado")
    plan = dict(**plan_objects(local, *layout(), credito.VIEWS, MARKER), clients=clients,
                publication=credito.PUBLICACAO, schemas=SCHEMAS, calendar_ddl=APPEND_CALENDAR,
                calendar_before=calendar_signature(local["dm_data"][:90]),
                calendar_after=calendar_signature(local["dm_data"]))
    plan["plan_sha256"] = digest(canonical(plan).encode("utf-8"))
    return plan


def verify_metadata(client, plan, name):
    info = client.lookup("tables", name)
    if info is None:
        return False
    columns = info.get("columns", [])
    fields = plan["shapes"][name][1]
    if (info.get("full_name") != name or info.get("owner") != client.user
            or [(c.get("name"), c.get("type_name")) for c in columns] != list(fields.items())):
        raise ValueError(f"identidade ou colunas divergentes em {name}")
    decimal_type = plan.get("decimal_type", "decimal(18,2)")
    if any(c.get("type_name") == "DECIMAL" and c.get("type_text", "").lower() != decimal_type for c in columns):
        raise ValueError(f"precisão divergente em {name}")
    if name in plan["views"]:
        observed = normalize_view(info.get("view_definition") or "", "gold")
        if info.get("table_type") != "VIEW" or observed != normalize_view(plan["views"][name], "gold"):
            raise ValueError(f"definição divergente em {name}")
    elif (info.get("table_type") != "MANAGED" or info.get("data_source_format") != "DELTA"
          or info.get("properties", {}).get(plan.get("marker", MARKER)) != "1"
          or any(c.get("nullable") is not False for c in columns)):
        raise ValueError(f"tabela fora do contrato em {name}")
    return True


def verify_rows(client, plan, name):
    _, fields, keys = plan["shapes"][name]
    expressions = [
        f"hex({field}) AS {field}" if kind == "BINARY" else
        field if kind == "STRING" else f"CAST({field} AS STRING) AS {field}"
        for field, kind in fields.items()
    ]
    actual = client.sql(f"SELECT {', '.join(expressions)} FROM {name} ORDER BY {', '.join(keys)}")
    if not actual and name not in plan["views"]:
        return False
    if sorted(map(canonical, actual)) != sorted(map(canonical, plan["expected"][name])):
        raise ValueError(f"dados divergentes em {name}")
    return True


def check_calendar(client, plan):
    rows = client.sql(f"""
        SELECT concat_ws('|', sort_array(collect_list(concat_ws(':',
               CAST(dt_data AS STRING), CAST(nr_ano AS STRING), CAST(nr_mes AS STRING),
               CAST(nr_dia AS STRING), CAST(fl_fim_mes AS STRING))))) AS assinatura
        FROM {CALENDAR}
    """)
    if rows == [{"assinatura": plan["calendar_before"]}]:
        return False
    if rows != [{"assinatura": plan["calendar_after"]}]:
        raise ValueError("calendário remoto diverge das versões revisadas")
    return True


def check_references(client, plan):
    if "base" in plan:
        base = plan["base"]
        for name in base["shapes"]:
            if not verify_metadata(client, base, name) or not verify_rows(client, base, name):
                raise ValueError(f"referência do primeiro lote não confirmada: {name}")
        return
    values = {f"c{i}": customer for i, customer in enumerate(plan["clients"])}
    refs = ", ".join(":" + key for key in values)
    customers = client.sql(
        "SELECT id_cliente FROM gold.cadastro.dm_cliente WHERE id_publicacao = :pub "
        f"AND id_cliente IN ({refs}) ORDER BY id_cliente", {**values, "pub": plan["publication"]},
    )
    if customers != [{"id_cliente": c} for c in plan["clients"]]:
        raise ValueError("clientes não conferem com a publicação de referência")


def check_references_with_clients(client, plan):
    check_references(client, plan)
    check_references(client, {key: plan[key] for key in ("clients", "publication")})


def publish(client, plan, report, *, read_only=False, reference_check=check_references):
    for name in ("raw", "bronze", "silver", "gold"):
        if not check_namespace(client, "catalogs", name):
            raise ValueError(f"catálogo ausente: {name}")
    if not check_namespace(client, "schemas", "raw.ingestao"):
        raise ValueError("schema raw.ingestao ausente")
    present_schemas = {name: check_namespace(client, "schemas", name, comment) for name, comment in plan["schemas"].items()}
    calendar = client.lookup("tables", CALENDAR)
    if (not calendar or calendar.get("full_name") != CALENDAR or calendar.get("owner") != client.user
            or calendar.get("table_type") != "MANAGED" or calendar.get("data_source_format") != "DELTA"
            or calendar.get("properties", {}).get("bdp.produtos.version") != "1"):
        raise ValueError("identidade do calendário divergente")
    expanded = check_calendar(client, plan)
    if ("base" in plan or plan.get("require_existing")) and (not expanded or not all(present_schemas.values())):
        raise ValueError("o lote complementar exige os schemas e o calendário existentes")
    reference_check(client, plan)
    present = {
        name: present_schemas.get(name.rsplit(".", 1)[0], True) and verify_metadata(client, plan, name)
        for name in plan["shapes"]
    }
    complete = {name: found and verify_rows(client, plan, name) for name, found in present.items()}
    if any(present[name] for name in plan["views"]) and (
        not expanded or not all(complete[name] for name in plan["merges"])
    ):
        raise ValueError("views existentes com base incompleta")
    if read_only:
        if not expanded or not all(complete.values()):
            raise ValueError("releitura exige lote publicado integralmente")
        return

    def change(name, statement, values=None):
        client.sql(statement, values)
        report["writes"].append(name)
        print(name, flush=True)

    for name, exists in present_schemas.items():
        if not exists:
            change(name, f"CREATE SCHEMA {name} COMMENT '{plan['schemas'][name]}'")
            if not check_namespace(client, "schemas", name, plan["schemas"][name]):
                raise ValueError(f"schema não confirmado: {name}")
    if not expanded:
        change(CALENDAR + " (+91 datas)", plan["calendar_ddl"])
        if not check_calendar(client, plan):
            raise ValueError("extensão do calendário não confirmada")
    write_targets(plan, present, complete, change, client)


def write_targets(plan, present, complete, change, client):
    for name in plan["shapes"]:
        if complete[name]:
            continue
        if not present[name]:
            change(name, plan["ddl"][name])
            if not verify_metadata(client, plan, name):
                raise ValueError(f"objeto não confirmado: {name}")
        if name in plan["merges"]:
            merge = plan["merges"][name]
            change(name + " (carga)", merge["statement"], merge["parameters"])
        if not verify_rows(client, plan, name):
            raise ValueError(f"carga não confirmada: {name}")


def publish_existing_tables(client, plan, report, *, read_only=False, reference_check):
    for catalog in sorted({name.split(".")[0] for name in plan["schemas"]}):
        if not check_namespace(client, "catalogs", catalog):
            raise ValueError(f"catálogo ausente: {catalog}")
    for name, comment in plan["schemas"].items():
        if not check_namespace(client, "schemas", name, comment):
            raise ValueError(f"schema ausente: {name}")
    reference_check(client, plan)
    present = {name: verify_metadata(client, plan, name) for name in plan["shapes"]}
    complete = {name: found and verify_rows(client, plan, name) for name, found in present.items()}
    if read_only:
        if not all(complete.values()):
            raise ValueError("releitura exige lote publicado integralmente")
        return

    def change(name, statement, values=None):
        client.sql(statement, values)
        report["writes"].append(name)
        print(name, flush=True)

    write_targets(plan, present, complete, change, client)


def run(build, plan_path, report_path, description, argv=None, *, publish_batch=publish):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--cli", default="databricks")
    for option in ("profile", "host", "warehouse", "expected-plan-sha256"):
        parser.add_argument("--" + option)
    args = parser.parse_args(argv)
    if args.execute and not all((args.profile, args.host, args.warehouse, args.expected_plan_sha256)):
        parser.error("--execute exige perfil, host, warehouse e --expected-plan-sha256")
    client = None
    report = {"writes": []}
    rc = 1
    try:
        plan = build()
        report["plan_sha256"] = plan["plan_sha256"]
        if not args.execute:
            write_report(plan_path, plan)
            print(json.dumps({"mode": "local", "plan_sha256": plan["plan_sha256"]}))
            return 0
        if args.expected_plan_sha256 != plan["plan_sha256"]:
            raise ValueError("o plano diverge do hash revisado")
        client = Client(args.cli, args.profile, args.warehouse, args.host)
        client.preflight()
        report["warehouse_initial"] = client.initial_state
        publish_batch(client, plan, report)
        print("Releitura em andamento", flush=True)
        publish_batch(client, plan, report, read_only=True)
        report["replay_read_only"] = True
        report["rows"] = plan["counts"] if "counts" in plan else {
            name: len(rows) for name, rows in plan["expected"].items()
        }
        rc = 0
    except (OSError, ValueError, KeyError, RuntimeError, sqlite3.Error) as exc:
        report["error_type"] = type(exc).__name__
        print(f"Crédito Databricks: {exc}", file=sys.stderr, flush=True)
    finally:
        if client is not None:
            try:
                report["warehouse_final"] = client.stop_if_started()
            except (OSError, ValueError, KeyError, RuntimeError) as exc:
                report["warehouse_final"] = "unconfirmed"
                print(f"Crédito Databricks: {exc}", file=sys.stderr)
                rc = 1
            report["return_code"] = rc
            try:
                write_report(report_path, {**report, "statement_ids": client.statements})
            except OSError:
                print("Relatório da execução indisponível", file=sys.stderr)
                rc = 1
            print(json.dumps(report))
    return rc


def main(argv=None):
    return run(build_plan, PLAN, REPORT, __doc__, argv)


if __name__ == "__main__":
    raise SystemExit(main())
