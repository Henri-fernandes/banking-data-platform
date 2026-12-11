"""Prepare a fixed customer cohort offline; remote execution requires separate authorization."""
from __future__ import annotations

import argparse
import base64
from collections import Counter
from contextlib import closing
from datetime import date
import json
from pathlib import Path
import re
import sqlite3
import sys

import customer_geography as local
import databricks_customer_fixture as shared

ROOT = Path(__file__).resolve().parents[1]
DDL = ROOT / "sql/databricks/002_customer_geography.sql"
SCHEMA = "bdp_customer_pilot"
TABLES = ("raw_artifact", "bronze_state_reference", "bronze_customer_reference", "dataset_release")
VIEW = "silver_customer_geography"
MARKER = "bdp.customer_geography.version"
PIPELINE_ID = "prepared.databricks.customer_geography.v1"
SCALE_PIPELINE_ID = "prepared.databricks.customer_geography_scale.v1"


def normalize(rows, columns):
    result = []
    for source in rows:
        if set(source) != {name for name, _, _ in columns}:
            raise ValueError("result columns differ from snapshot schema")
        row = dict(source)
        for name, kind, nullable in columns:
            value = row[name]
            if value is None:
                if not nullable:
                    raise ValueError("unexpected null in result")
            elif kind == "LONG":
                if type(value) is not int and not (isinstance(value, str) and re.fullmatch(r"-?[0-9]+", value)):
                    raise ValueError("expected integer result")
                row[name] = int(value)
            elif kind == "TIMESTAMP":
                row[name] = shared.timestamp(value)
            elif kind == "DATE":
                if date.fromisoformat(value).isoformat() != value:
                    raise ValueError("expected ISO date result")
            elif kind == "BINARY":
                payload = value if isinstance(value, bytes) else base64.b64decode(value.replace("\r", "").replace("\n", ""), validate=True)
                row[name] = base64.b64encode(payload).decode("ascii")
            elif not isinstance(value, str):
                raise ValueError("expected string result")
        result.append(row)
    return result


def open_snapshot(path):
    con = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    try:
        with closing(sqlite3.connect(":memory:")) as reference:
            reference.executescript(local.DDL.read_text(encoding="utf-8"))
            if (local.schema(con) != local.schema(reference) or con.execute("PRAGMA application_id").fetchone()[0] != 1111773255
                    or con.execute("PRAGMA user_version").fetchone()[0] != 1 or con.execute("PRAGMA foreign_key_check").fetchall()
                    or con.execute("PRAGMA integrity_check").fetchone()[0] != "ok"):
                raise ValueError("snapshot is not the local geography schema v1")
    except BaseException:
        con.close()
        raise
    return con


def snapshot_columns(con):
    return {table: [(r[1], "DATE" if r[1] == "reference_date" else "TIMESTAMP" if r[1] in ("captured_at", "published_at")
                    else {"TEXT": "STRING", "INTEGER": "LONG", "BLOB": "BINARY"}[r[2]], not bool(r[3]))
                   for r in con.execute(f"PRAGMA table_info({table})")] for table in (*TABLES, VIEW)}


def load_snapshot(path, cohort="pilot"):
    if cohort == "scale":
        return load_scale_snapshot(path)
    if cohort != "pilot":
        raise ValueError("unsupported cohort")
    with closing(open_snapshot(path)) as con:
        tables = {t: [dict(r) for r in con.execute(f"SELECT * FROM {t}")] for t in TABLES}
        if [len(tables[t]) for t in TABLES] != [2, 27, 3, 1]:
            raise ValueError("only the three-customer pilot A may be transferred")
        release = tables["dataset_release"][0]
        customer, _ = local.verify_artifact(con, release["customer_artifact_id"], "customers")
        state, states = local.verify_artifact(con, release["state_artifact_id"], "states")
        seed = (ROOT / "fixtures/customer_reference/2026-01-31_v2.csv").read_bytes()
        identity = local.digest(local.canonical([customer["source_name"], customer["reference_date"], customer["artifact_id"], state["artifact_id"], local.BUNDLE_HASH]).encode())
        if (customer["payload"] != seed or customer["status"] != "published" or state["status"] != "published"
                or release["reference_date"] != "2026-01-31" or release["revision"] != 1
                or release["release_id"] != identity or release["contract_bundle_sha256"] != local.BUNDLE_HASH
                or release["contract_manifest"] != local.MANIFEST):
            raise ValueError("snapshot release differs from pilot A")
        columns = snapshot_columns(con)
        actual_view = [dict(r) for r in con.execute(f"SELECT * FROM {VIEW}")]
        lookup = {s[1]: s for s in states}
        expected_view = []
        for customer_id, customer_type, code in local.customer.parse_customers(seed):
            state_id, _, name, region_id, region_name = lookup[code]
            expected_view.append(dict(release_id=identity, reference_date=release["reference_date"], revision=1,
                                      customer_id=customer_id, customer_type=customer_type, state_code=code, state_id=state_id,
                                      state_name=name, region_id=region_id, region_name=region_name,
                                      customer_artifact_id=customer["artifact_id"], state_artifact_id=state["artifact_id"]))
        if sorted(map(local.canonical, actual_view)) != sorted(map(local.canonical, expected_view)):
            raise ValueError("snapshot Silver differs from the validated relationship")
        return dict(tables={t: normalize(rows, columns[t]) for t, rows in tables.items()}, view=normalize(actual_view, columns[VIEW]),
                    columns=columns, counts=dict(raw_artifacts=2, states=27, customers=3, releases=1, silver_rows=3))


def load_scale_snapshot(path):
    import customer_geography_scale as scale
    if scale.CONFIG["customer_count"] != 300 or scale.CONFIG["reference_dates"] != ["2026-01-31", "2026-02-28", "2026-03-31"]:
        raise ValueError("only the approved 300-customer cohort is supported")
    with closing(open_snapshot(path)) as con, closing(sqlite3.connect(":memory:", isolation_level=None)) as reference:
        columns = snapshot_columns(con)
        tables = {t: normalize([dict(r) for r in con.execute(f"SELECT * FROM {t}")], columns[t]) for t in TABLES}
        if [len(tables[t]) for t in TABLES] != [4, 27, 900, 3]:
            raise ValueError("snapshot differs from the complete scale cohort")
        states = [r for r in tables["raw_artifact"] if r["source_name"] == local.STATE_CONTRACT["source_name"]]
        if len(states) != 1:
            raise ValueError("one state artifact required")
        for row in tables["raw_artifact"]:
            local.verify_artifact(con, row["artifact_id"], "states" if row in states else "customers")
        state = states[0]
        reference.row_factory = sqlite3.Row
        reference.executescript(local.DDL.read_text(encoding="utf-8"))
        capture = local.make_capture(base64.b64decode(state["payload"], validate=True), state["captured_at"])
        rebuilt = scale.run_batch(reference, capture)
        for table in TABLES:
            expected = normalize([dict(r) for r in reference.execute(f"SELECT * FROM {table}")], columns[table])
            def comparable(rows):
                return sorted(local.canonical({k: v for k, v in row.items() if k not in ("captured_at", "published_at")}) for row in rows)
            if comparable(tables[table]) != comparable(expected):
                raise ValueError("snapshot content differs from the versioned scale generator")
        view = normalize([dict(r) for r in con.execute(f"SELECT * FROM {VIEW}")], columns[VIEW])
        expected_view = normalize([dict(r) for r in reference.execute(f"SELECT * FROM {VIEW}")], columns[VIEW])
        if sorted(map(local.canonical, view)) != sorted(map(local.canonical, expected_view)):
            raise ValueError("snapshot Silver differs from the rebuilt scale relationship")
        return dict(cohort="scale", tables=tables, view=view, columns=columns, generator=rebuilt["generator"],
                    counts=dict(raw_artifacts=4, states=27, customers=900, releases=3, silver_rows=900, distinct_customers=300))


def ddl_statements(catalog, schema=SCHEMA):
    if schema not in (SCHEMA, "bdp_customer_scale"):
        raise ValueError("unsupported cohort namespace")
    text = re.sub(r"--[^\n]*", "", DDL.read_text(encoding="utf-8")).replace("__CATALOG__", catalog)
    text = text.replace("." + SCHEMA, "." + schema)
    return [s.strip() for s in text.split(";") if s.strip()]


def build_plan(bundle, catalog="workspace"):
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", catalog):
        raise ValueError("catalog identifier refused")
    cohort = bundle.get("cohort", "pilot")
    if cohort not in ("pilot", "scale"):
        raise ValueError("unsupported cohort")
    schema = SCHEMA if cohort == "pilot" else "bdp_customer_scale"
    steps = []
    class Recorder:
        def sql(self, statement, values=None):
            steps.append(dict(statement=statement, parameters=values or {}))
    expressions = {"payload": "unbase64(:value)", "reference_date": "CAST(:value AS DATE)",
                   "captured_at": "CAST(:value AS TIMESTAMP)", "published_at": "CAST(:value AS TIMESTAMP)"}
    keys = dict(raw_artifact=["artifact_id"], bronze_state_reference=["artifact_id", "state_id"],
                bronze_customer_reference=["artifact_id", "customer_id"], dataset_release=["release_id"])
    groups = {}
    for table in TABLES:
        start = len(steps)
        rows = [dict(row, status="pending") if table == "raw_artifact" else dict(row) for row in bundle["tables"][table]]
        casts = dict(expressions, **{name: "CAST(:value AS BIGINT)" for name, kind, _ in bundle["columns"][table] if kind == "LONG"})
        chunk = 1 if cohort == "scale" and table == "raw_artifact" else 10
        for offset in range(0, len(rows), chunk):
            shared.merge_rows(Recorder(), f"{catalog}.{schema}.{table}", rows[offset:offset + chunk], casts, keys[table])
        groups[table] = steps[start:]
    pins = {chr(97 + i): row["artifact_id"] for i, row in enumerate(bundle["tables"]["raw_artifact"])}
    plan = dict(pipeline_id=PIPELINE_ID if cohort == "pilot" else SCALE_PIPELINE_ID, cohort=cohort, catalog=catalog, schema=schema, expected=bundle,
                ddl=ddl_statements(catalog, schema), stage_merges=[s for t in TABLES[:-1] for s in groups[t]],
                promote=dict(statement=f"UPDATE {catalog}.{schema}.raw_artifact SET status='published' WHERE status='pending' AND artifact_id IN ({','.join(':' + k for k in pins)})",
                             parameters=pins),
                release_merge=groups["dataset_release"][0], code_sha256=local.digest(Path(__file__).read_bytes()), ddl_sha256=local.digest(DDL.read_bytes()))
    plan["plan_sha256"] = local.digest(local.canonical(plan).encode())
    return plan


def prepare(client, plan):
    client.catalog = plan["catalog"]
    prefix = f"{plan['catalog']}.{plan['schema']}"
    objects = client.sql(f"SELECT table_name,table_type,data_source_format FROM {plan['catalog']}.information_schema.tables WHERE table_schema=:schema", {"schema": plan["schema"]})
    for obj in objects:
        table = obj["table_name"]
        if table not in (*TABLES, VIEW) or obj["table_type"] != ("VIEW" if table == VIEW else "MANAGED"):
            raise ValueError("namespace contains unexpected objects")
        if table in TABLES:
            if str(obj["data_source_format"]).upper() != "DELTA":
                raise ValueError("existing table is not Delta")
            props = client.sql(f"SHOW TBLPROPERTIES {prefix}.{table} ('{MARKER}')")
            if len(props) != 1 or props[0].get("value") != "1":
                raise ValueError("existing table is not marked as customer geography v1")
            check_columns(client, plan, table)
        else:
            check_view(client, plan)
    for statement in plan["ddl"]:
        client.sql(statement)
    for table in TABLES:
        check_columns(client, plan, table)
    check_view(client, plan)


def check_columns(client, plan, table):
    rows = client.sql(f"SELECT column_name,data_type,is_nullable FROM {plan['catalog']}.information_schema.columns WHERE table_schema=:schema AND table_name=:table ORDER BY ordinal_position", {"schema": plan["schema"], "table": table})
    wanted = [(name, kind, "YES" if nullable else "NO") for name, kind, nullable in plan["expected"]["columns"][table]]
    if [(r["column_name"], r["data_type"], r["is_nullable"]) for r in rows] != wanted:
        raise ValueError("remote columns differ from the cohort")


def check_view(client, plan):
    rows = client.sql(f"SELECT view_definition FROM {plan['catalog']}.information_schema.views WHERE table_schema=:schema AND table_name=:table", {"schema": plan["schema"], "table": VIEW})
    wanted = plan["ddl"][-1].split(" AS\n", 1)[1]
    if len(rows) != 1 or shared.normalize_view(rows[0]["view_definition"], plan["catalog"]) != shared.normalize_view(wanted, plan["catalog"]):
        raise ValueError("remote view differs from the cohort")


def read_table(client, plan, table):
    parts = []
    columns = plan["expected"]["columns"][table]
    for name, kind, _ in columns:
        expression = f"base64({name})" if kind == "BINARY" else f"CAST({name} AS STRING)" if kind == "DATE" else (
            f'date_format({name}, "yyyy-MM-dd\'T\'HH:mm:ss.SSSSSSXXX")' if kind == "TIMESTAMP" else name)
        parts.append(f"{expression} AS {name}")
    statement = f"SELECT {', '.join(parts)} FROM {plan['catalog']}.{plan['schema']}.{table}"
    if plan.get("cohort", "pilot") == "pilot":
        return normalize(client.sql(statement), columns)
    page_size = 1 if table == "raw_artifact" else 25
    expected = plan["expected"]["view"] if table == VIEW else plan["expected"]["tables"][table]
    result = []
    while True:
        page = normalize(client.sql(f"{statement} ORDER BY {', '.join(name for name, _, _ in columns)} LIMIT {page_size} OFFSET {len(result)}"), columns)
        if len(page) > page_size or len(result) + len(page) > len(expected):
            raise ValueError("remote page or row count exceeds the cohort limit")
        result.extend(page)
        if len(page) < page_size:
            return result


def reconcile(client, plan, complete=False, pending=False, sources_complete=False):
    seen = {}
    for table in TABLES:
        rows = read_table(client, plan, table)
        seen[table] = rows
        comparable = [dict(row, status="published") if pending and table == "raw_artifact" and row["status"] == "pending" else row for row in rows]
        actual = Counter(map(local.canonical, comparable))
        expected = Counter(map(local.canonical, plan["expected"]["tables"][table]))
        if actual - expected or ((complete or (sources_complete and table != "dataset_release")) and actual != expected):
            raise ValueError("remote content differs from the reviewed pilot snapshot")
    if complete:
        actual = Counter(map(local.canonical, read_table(client, plan, VIEW)))
        if actual != Counter(map(local.canonical, plan["expected"]["view"])):
            raise ValueError("remote Silver differs from the reviewed pilot snapshot")
    return seen


def publish(client, plan):
    existing = reconcile(client, plan, pending=True)
    if existing["dataset_release"]:
        reconcile(client, plan, complete=True)  # A published release cannot be repaired silently.
        return dict(plan["expected"]["counts"])
    for step in plan["stage_merges"]:
        client.sql(step["statement"], step["parameters"])
    reconcile(client, plan, pending=True, sources_complete=True)
    step = plan["promote"]
    client.sql(step["statement"], step["parameters"])
    reconcile(client, plan, sources_complete=True)
    step = plan["release_merge"]
    client.sql(step["statement"], step["parameters"])
    reconcile(client, plan, complete=True)
    return dict(plan["expected"]["counts"])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cohort", choices=("pilot", "scale"), default="pilot")
    parser.add_argument("--database", type=Path)
    parser.add_argument("--catalog", default="workspace")
    parser.add_argument("--plan-output", type=Path)
    parser.add_argument("--report-output", type=Path)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--cli", default="databricks")
    parser.add_argument("--profile")
    parser.add_argument("--host")
    parser.add_argument("--warehouse")
    parser.add_argument("--expected-plan-sha256")
    args = parser.parse_args(argv)
    scale = args.cohort == "scale"
    stem = "databricks_customer_geography_scale" if scale else "databricks_customer_geography"
    args.database = args.database or ROOT / ("artifacts/customer_geography_scale_pilot.sqlite3" if scale else "artifacts/customer_geography_pilot.sqlite3")
    args.plan_output = args.plan_output or ROOT / f"artifacts/{stem}_plan.json"
    args.report_output = args.report_output or ROOT / f"artifacts/{stem}_report.json"
    pipeline_id = SCALE_PIPELINE_ID if scale else PIPELINE_ID
    if args.execute and not all((args.profile, args.host, args.warehouse, args.expected_plan_sha256)):
        parser.error("--execute requires profile, host, warehouse and expected-plan-sha256")
    import bootstrap
    if Path(sys.prefix).resolve() != (ROOT / ".venv").resolve() or bootstrap.run(ROOT, "check"):
        return 1
    client, cleanup_failed = None, False
    try:
        paths = (args.database, args.plan_output, args.report_output, DDL, Path(__file__))
        if len({p.resolve() for p in paths}) != len(paths):
            raise ValueError("snapshot, plan, report and source paths must be distinct")
        output = args.report_output if args.execute else args.plan_output
        if output.exists():
            if scale and not args.execute:
                with output.open("rb") as stream:
                    encoded = stream.read(2 * 1024 * 1024 + 1)
                if len(encoded) > 2 * 1024 * 1024:
                    raise ValueError("scale plan exceeds the 2 MiB local output limit")
                old = json.loads(encoded.decode("utf-8"), object_pairs_hook=local.unique_object)
            else:
                old = local.read_json_file(output)
            if not isinstance(old, dict) or old.get("pipeline_id") != pipeline_id:
                raise ValueError("output belongs to another application")
        plan = build_plan(load_snapshot(args.database, args.cohort), args.catalog)
        if not args.execute:
            local.write_report(output, plan)
            print(json.dumps(dict(mode="prepared_only", target=f"{args.catalog}.{plan['schema']}", plan_sha256=plan["plan_sha256"], counts=plan["expected"]["counts"])))
            return 0
        if args.expected_plan_sha256 != plan["plan_sha256"]:
            raise ValueError("reviewed plan differs from current snapshot or code")
        client = shared.Client(args.cli, args.profile, args.warehouse, args.host)
        client.preflight()
        prepare(client, plan)
        first = publish(client, plan)
        replay = publish(client, plan)
        report = dict(pipeline_id=pipeline_id, plan_sha256=plan["plan_sha256"], target=f"{args.catalog}.{plan['schema']}",
                      first_load=first, replay=replay, statement_ids=client.statements)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, TimeoutError, sqlite3.Error) as error:
        print(f"Databricks geography: {error}", file=sys.stderr)
        return 1
    finally:
        if client is not None:
            try:
                stopped = client.stop_if_started()
            except (OSError, ValueError, RuntimeError, TimeoutError) as error:
                print(f"warehouse cleanup failed: {error}", file=sys.stderr)
                cleanup_failed = True
    if cleanup_failed:
        return 1
    report["warehouse_final"] = stopped
    try:
        local.write_report(output, report)
    except OSError:
        print("report could not be saved; remote data may already be published", file=sys.stderr)
        return 1
    print(json.dumps({k: v for k, v in report.items() if k != "statement_ids"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
