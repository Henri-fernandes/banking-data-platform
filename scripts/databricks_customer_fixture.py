"""Materialize only DATA-001's three synthetic artifacts using an existing CLI."""
from __future__ import annotations

import argparse
import base64
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time
from urllib.parse import urlsplit

import customer_fixture as local

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "bdp_fixture"
RAW = "bdp_fixture.raw_artifact"
BRONZE = "bdp_fixture.bronze_customer_reference"
CURRENT = "bdp_fixture.bronze_customer_current"
HASHES = (
    "237c9e0647dd6963d3e9235808a9d0d21900093665dec85b13de2effb445ec84",
    "b53131d31fe18eafca00eb491fed1e211b7fcef0e1ed0913539549a1ff10dc95",
    "04981f6fbeefca76004973faa4f6fe396ca39b85b6c9148af9c690dfade62dc0",
)


def timestamp(value: str) -> str:
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("timestamp must have timezone")
    return parsed.astimezone(timezone.utc).isoformat()


def records(con, table):
    cursor = con.execute(f"SELECT * FROM {table}")  # fixed internal identifiers
    return [dict(zip([c[0] for c in cursor.description], row)) for row in cursor]


def load_snapshot(path: Path):
    """Read-only input; compare all bytes/rows with the authorized versioned batch."""
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as con:
        raw = sorted(records(con, "raw_artifact"), key=lambda r: r["revision"])
        bronze = records(con, "bronze_customer_reference")
    with closing(sqlite3.connect(":memory:", isolation_level=None)) as expected:
        expected.executescript((ROOT / "sql/local/001_customer_fixture.sql").read_text(encoding="utf-8"))
        for name, identity in zip(("v1", "v2", "invalid"), HASHES):
            payload = (ROOT / f"fixtures/customer_reference/2026-01-31_{name}.csv").read_bytes()
            if local.ingest(expected, payload, "2026-01-31")["artifact_id"] != identity:
                raise ValueError("versioned fixture differs from authorized batch")
        wanted = sorted(records(expected, "raw_artifact"), key=lambda r: r["revision"])
        wanted_bronze = records(expected, "bronze_customer_reference")
    for rows in (raw, wanted):
        for row in rows:
            row["captured_at"] = timestamp(row["captured_at"])
    if [{k: v for k, v in r.items() if k != "captured_at"} for r in raw] != [
        {k: v for k, v in r.items() if k != "captured_at"} for r in wanted
    ] or sorted(bronze, key=lambda r: (r["artifact_id"], r["row_number"])) != sorted(
        wanted_bronze, key=lambda r: (r["artifact_id"], r["row_number"])
    ):
        raise ValueError("snapshot differs from authorized batch")
    for row in raw:
        row["payload"] = base64.b64encode(row["payload"]).decode("ascii")
    return raw, bronze


class Client:
    def __init__(self, cli, profile, warehouse, host, deadline=120):
        self.cli, self.profile, self.warehouse = str(cli), profile, warehouse
        parsed = urlsplit(host)
        if parsed.scheme != "https" or not parsed.hostname or parsed.path not in ("", "/") or parsed.username or parsed.port:
            raise ValueError("expected host must be an HTTPS workspace origin")
        self.host = parsed.hostname
        self.deadline, self.catalog = deadline, None
        self.initial_state = None
        self.statements = []

    def command(self, *args):
        try:
            result = subprocess.run([self.cli, *args, "--profile", self.profile],
                                    capture_output=True, text=True, encoding="utf-8", timeout=45)
        except (OSError, subprocess.TimeoutExpired) as error:
            raise RuntimeError("CLI unavailable or timed out; raw output suppressed") from None
        if result.returncode:
            raise RuntimeError("CLI command failed; raw output suppressed")
        return result.stdout

    def api(self, method, path, payload=None):
        args = ["api", method, path]
        if method == "post" and payload is None:
            payload = {}
        if payload is not None:
            args.extend(["--json", json.dumps(payload, separators=(",", ":"))])
        return json.loads(self.command(*args))

    def preflight(self):
        description = self.command("auth", "describe")
        hosts = {urlsplit(u).hostname for u in re.findall(r"https://[^\s\x1b]+", description)}
        if hosts != {self.host}:
            raise ValueError("CLI profile does not match the authorized host")
        user = json.loads(self.command("current-user", "me", "--output", "json"))
        if user.get("active") is not True:
            raise ValueError("active identity required")
        warehouse = self.api("get", f"/api/2.0/sql/warehouses/{self.warehouse}")
        if warehouse.get("cluster_size") != "2X-Small" or warehouse.get("enable_serverless_compute") is not True:
            raise ValueError("expected existing 2X-Small serverless warehouse")
        if warehouse.get("state") not in ("STOPPED", "RUNNING"):
            raise ValueError("warehouse must be stable before this run")
        self.initial_state = warehouse["state"]

    def sql(self, statement, values=None):
        payload = dict(warehouse_id=self.warehouse, statement=statement, wait_timeout="0s",
                       disposition="INLINE", format="JSON_ARRAY", row_limit=50, byte_limit=20000)
        if self.catalog:
            payload["catalog"] = self.catalog
        if values:
            payload["parameters"] = [dict(name=k, value=v) for k, v in values.items()]
        end = time.monotonic() + self.deadline
        reply = self.api("post", "/api/2.0/sql/statements", payload)
        identity = reply.get("statement_id")
        if identity:
            self.statements.append(identity)
        while reply["status"]["state"] in ("PENDING", "RUNNING"):
            if time.monotonic() >= end:
                self.api("post", f"/api/2.0/sql/statements/{identity}/cancel")
                raise TimeoutError("statement deadline exceeded; cancellation requested")
            time.sleep(1)
            reply = self.api("get", f"/api/2.0/sql/statements/{identity}")
        state = reply["status"]["state"]
        if state != "SUCCEEDED":
            raise RuntimeError(f"statement failed: {state}")
        manifest, result = reply.get("manifest", {}), reply.get("result", {})
        if manifest.get("truncated") or manifest.get("total_chunk_count", 0) > 1 or result.get("next_chunk_index") is not None or result.get("external_links"):
            raise ValueError("incomplete statement result refused")
        columns = [c["name"] for c in manifest.get("schema", {}).get("columns", [])]
        return [dict(zip(columns, row)) for row in result.get("data_array", [])]

    def stop_if_started(self):
        if self.initial_state != "STOPPED":
            return "preserved"
        self.command("warehouses", "stop", self.warehouse, "--no-wait")
        end = time.monotonic() + 60
        while time.monotonic() < end:
            state = self.api("get", f"/api/2.0/sql/warehouses/{self.warehouse}")["state"]
            if state == "STOPPED":
                return state
            time.sleep(2)
        raise TimeoutError("warehouse stop not confirmed")


def ddl_statements():
    text = (ROOT / "sql/databricks/001_customer_fixture.sql").read_text(encoding="utf-8")
    text = re.sub(r"--[^\n]*", "", text)
    return [part.strip() for part in text.split(";") if part.strip()]


def normalize_view(text, catalog):
    return re.sub(r"\s+", "", text.lower().replace("`", "").replace(catalog.lower() + ".", "")).rstrip(";")


def prepare(client):
    client.catalog = client.sql("SELECT current_catalog() AS catalog")[0]["catalog"]
    if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", client.catalog):
        raise ValueError("catalog identifier refused")
    objects = client.sql(f"SELECT table_name, table_type FROM {client.catalog}.information_schema.tables WHERE table_schema=:schema", {"schema": SCHEMA})
    expected = {"raw_artifact": "MANAGED", "bronze_customer_reference": "MANAGED", "bronze_customer_current": "VIEW"}
    for obj in objects:
        if expected.get(obj["table_name"]) != obj["table_type"]:
            raise ValueError("namespace contains unexpected objects")
        if obj["table_type"] == "MANAGED":
            props = client.sql(f"SHOW TBLPROPERTIES {SCHEMA}.{obj['table_name']} ('bdp.fixture.version')")
            if len(props) != 1 or props[0].get("value") != "1":
                raise ValueError("existing table is not marked as fixture v1")
    statements = ddl_statements()
    for statement in statements:
        client.sql(statement)
    signatures = {
        "raw_artifact": [("artifact_id", "STRING"), ("source_name", "STRING"), ("reference_date", "DATE"),
                         ("revision", "LONG"), ("sha256", "STRING"), ("byte_count", "LONG"), ("payload", "BINARY"),
                         ("captured_at", "TIMESTAMP"), ("status", "STRING"), ("row_count", "LONG"), ("error_message", "STRING")],
        "bronze_customer_reference": [("artifact_id", "STRING"), ("row_number", "LONG")] +
                                     [(c["name"], "STRING") for c in local.CONTRACT["columns"]],
    }
    for table, signature in signatures.items():
        columns = client.sql(f"SELECT column_name, data_type, is_nullable FROM {client.catalog}.information_schema.columns WHERE table_schema=:schema AND table_name=:table ORDER BY ordinal_position", {"schema": SCHEMA, "table": table})
        if [(r["column_name"], r["data_type"]) for r in columns] != signature or any(
            r["is_nullable"] != ("YES" if r["column_name"] == "error_message" else "NO") for r in columns
        ):
            raise ValueError("remote table columns differ from fixture v1")
    view = client.sql(f"SELECT view_definition FROM {client.catalog}.information_schema.views WHERE table_schema=:schema AND table_name='bronze_customer_current'", {"schema": SCHEMA})
    expected_view = statements[-1].split(" AS\n", 1)[1]
    if len(view) != 1 or normalize_view(view[0]["view_definition"], client.catalog) != normalize_view(expected_view, client.catalog):
        raise ValueError("existing view definition differs from fixture v1")


def merge_rows(client, table, rows, expressions, keys):
    if not rows:
        return
    columns = list(rows[0])
    parameters, selects = {}, []
    for index, row in enumerate(rows):
        parts = []
        for column in columns:
            name = f"p{index}_{column}"
            value = row[column]
            parameters[name] = None if value is None else str(value)
            parts.append(expressions.get(column, ":value").replace(":value", f":{name}") + f" AS {column}")
        selects.append("SELECT " + ", ".join(parts))
    client.sql(f"MERGE INTO {table} t USING ({' UNION ALL '.join(selects)}) s ON " +
               " AND ".join(f"t.{key}=s.{key}" for key in keys) +
               f" WHEN NOT MATCHED THEN INSERT ({', '.join(columns)}) VALUES ({', '.join('s.' + c for c in columns)})", parameters)


def compare_raw(actual, expected, pending=False):
    for row in actual:
        if pending and row["status"] == "pending":
            row["status"] = "published"
    if sorted(actual, key=lambda r: r["artifact_id"]) != sorted(expected, key=lambda r: r["artifact_id"]):
        raise ValueError("remote RAW differs from authorized snapshot")


def reconcile(client, raw, bronze, pending=False):
    actual = client.sql(f"SELECT artifact_id, source_name, CAST(reference_date AS STRING) reference_date, revision, sha256, byte_count, base64(payload) payload, date_format(captured_at, \"yyyy-MM-dd'T'HH:mm:ss.SSSSSSXXX\") captured_at, status, row_count, error_message FROM {RAW}")
    for row in actual:
        for key in ("revision", "byte_count", "row_count"):
            row[key] = int(row[key])
        row["captured_at"] = timestamp(row["captured_at"])
        # Spark emits RFC2045 MIME wrapping. Normalize only the representation;
        # byte identity is still checked against both SHA-256 and the snapshot.
        row["payload"] = row["payload"].replace("\r", "").replace("\n", "")
        if hashlib.sha256(base64.b64decode(row["payload"], validate=True)).hexdigest() != row["sha256"]:
            raise ValueError("remote payload checksum mismatch")
    compare_raw(actual, raw, pending)
    actual_bronze = client.sql(f"SELECT * FROM {BRONZE}")
    for row in actual_bronze:
        row["row_number"] = int(row["row_number"])
    order = lambda r: (r["artifact_id"], r["row_number"])
    if sorted(actual_bronze, key=order) != sorted(bronze, key=order):
        raise ValueError("remote Bronze differs from authorized snapshot")


def publish(client, raw, bronze):
    staged = [dict(row, status="pending" if row["status"] == "published" else row["status"]) for row in raw]
    merge_rows(client, RAW, staged, {"payload": "unbase64(:value)", "reference_date": "CAST(:value AS DATE)",
               "captured_at": "CAST(:value AS TIMESTAMP)", **{k: "CAST(:value AS BIGINT)" for k in ("revision", "byte_count", "row_count")}}, ["artifact_id"])
    merge_rows(client, BRONZE, bronze, {"row_number": "CAST(:value AS BIGINT)"}, ["artifact_id", *local.CONTRACT["primary_key"]])
    reconcile(client, raw, bronze, pending=True)
    identities = [r["artifact_id"] for r in raw if r["status"] == "published"]
    client.sql(f"UPDATE {RAW} SET status='published' WHERE status='pending' AND artifact_id IN (:a, :b)", dict(zip(("a", "b"), identities)))
    reconcile(client, raw, bronze)
    current = client.sql(f"SELECT artifact_id, row_number, customer_id, customer_type, state_code FROM {CURRENT}")
    for row in current:
        row["row_number"] = int(row["row_number"])
    if sorted(current, key=lambda r: r["customer_id"]) != sorted([r for r in bronze if r["artifact_id"] == HASHES[1]], key=lambda r: r["customer_id"]):
        raise ValueError("current view differs from revision 2")
    return {"raw_artifacts": len(raw), "bronze_rows": len(bronze), "current_rows": len(current)}


def batch_quality(raw):
    artifacts = [dict(artifact_id=row["artifact_id"], **local.quality_report(
        base64.b64decode(row["payload"], validate=True), row["status"], row["row_count"])) for row in raw]
    totals = {key: sum(a[key] for a in artifacts) if all(a[key] is not None for a in artifacts) else None
              for key in ("received_rows", "published_rows", "rejected_rows")}
    return dict(artifacts=artifacts, totals=totals)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", default="databricks")
    parser.add_argument("--profile", required=True)
    parser.add_argument("--host", required=True, help="Authorized workspace HTTPS origin")
    parser.add_argument("--warehouse", required=True)
    parser.add_argument("--database", type=Path, default=ROOT / "artifacts/customer_fixture.sqlite3")
    args = parser.parse_args(argv)
    import bootstrap
    if Path(sys.prefix).resolve() != (ROOT / ".venv").resolve() or bootstrap.run(ROOT, "check"):
        return 1
    client, report, failed = None, {}, False
    try:
        raw, bronze = load_snapshot(args.database)
        print("snapshot: authorized 3 artifacts / 6 rows", flush=True)
        client = Client(args.cli, args.profile, args.warehouse, args.host)
        client.preflight()
        print("preflight: identity and existing warehouse confirmed", flush=True)
        prepare(client)
        print("schema: fixture objects verified", flush=True)
        report["before_load"] = {
            "raw_status_counts": client.sql(f"SELECT status, count(*) AS rows FROM {RAW} GROUP BY status ORDER BY status"),
            "current_rows": int(client.sql(f"SELECT count(*) AS rows FROM {CURRENT}")[0]["rows"]),
        }
        print("before load: " + json.dumps(report["before_load"]), flush=True)
        report["first_load"] = publish(client, raw, bronze)
        print("load: reconciled and published", flush=True)
        report["replay"] = publish(client, raw, bronze)
        report["quality"] = batch_quality(raw)
        report.update(catalog=client.catalog, schema=SCHEMA, logical_replay_equal=report["first_load"] == report["replay"],
                      artifact_ids=list(HASHES), statement_ids=client.statements,
                      checked_at=datetime.now(timezone.utc).isoformat())
    except (OSError, ValueError, RuntimeError, TimeoutError, sqlite3.Error) as error:
        print(f"databricks fixture: {error}", file=sys.stderr)
        failed = True
    finally:
        if client:
            try:
                state = client.stop_if_started()
                print(f"warehouse: {state}", flush=True)
            except (RuntimeError, ValueError, TimeoutError) as error:
                print(f"warehouse cleanup: {error}", file=sys.stderr)
                failed = True
    if failed:
        return 1
    report["warehouse_final"] = state
    destination = ROOT / "artifacts/databricks_customer_fixture_report.json"
    try:
        local.write_report(destination, report)
    except OSError:
        print("quality report could not be saved; remote data was already published", file=sys.stderr)
        return 1
    print(json.dumps({k: v for k, v in report.items() if k not in ("statement_ids", "artifact_ids")}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
