from contextlib import closing, redirect_stdout, redirect_stderr
import base64
import copy
import io
import json
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import customer_geography as local
import customer_geography_scale as scale
import databricks_customer_geography as remote
from test_customer_geography import state_payload


class FakeClient:
    """Transport model only: does not parse/execute Spark SQL or access credentials."""
    def __init__(self, plan):
        self.plan = plan
        self.catalog = plan["catalog"]
        self.data = {table: [] for table in remote.TABLES}
        self.calls, self.statements = [], []
        self.fail_table = None
        self.stopped = False
        self.foreign = False
        self.marker = "1"

    def preflight(self):
        pass

    def stop_if_started(self):
        self.stopped = True
        return "STOPPED"

    def sql(self, statement, values=None):
        self.calls.append((statement, values))
        if "information_schema.tables" in statement:
            rows = [dict(table_name=t, table_type="MANAGED", data_source_format="DELTA") for t in remote.TABLES]
            rows.append(dict(table_name=remote.VIEW, table_type="VIEW", data_source_format=None))
            return rows + ([dict(table_name="unrelated", table_type="MANAGED", data_source_format="DELTA")] if self.foreign else [])
        if statement.startswith("SHOW TBLPROPERTIES"):
            return [{"key": remote.MARKER, "value": self.marker}]
        if "information_schema.columns" in statement:
            return [dict(column_name=name, data_type=kind, is_nullable="YES" if nullable else "NO")
                    for name, kind, nullable in self.plan["expected"]["columns"][values["table"]]]
        if "information_schema.views" in statement:
            return [{"view_definition": self.plan["ddl"][-1].split(" AS\n", 1)[1]}]
        if statement.startswith("CREATE"):
            return []
        if statement.startswith("MERGE"):
            table = statement.split()[2].split(".")[-1]
            if self.fail_table == table:
                raise RuntimeError("controlled transport failure")
            incoming = {}
            for key, value in values.items():
                number, column = key.split("_", 1)
                incoming.setdefault(number, {})[column] = value
            keys = {"raw_artifact": ["artifact_id"], "bronze_state_reference": ["artifact_id", "state_id"],
                    "bronze_customer_reference": ["artifact_id", "customer_id"], "dataset_release": ["release_id"]}[table]
            rows = remote.normalize(list(incoming.values()), self.plan["expected"]["columns"][table])
            for row in rows:
                if not any(all(old[k] == row[k] for k in keys) for old in self.data[table]):
                    self.data[table].append(row)
            return []
        if statement.startswith("UPDATE"):
            for row in self.data["raw_artifact"]:
                if row["artifact_id"] in values.values() and row["status"] == "pending":
                    row["status"] = "published"
            return []
        if statement.startswith("SELECT"):
            table = re.search(r"FROM\s+([A-Za-z0-9_.]+)", statement).group(1).split(".")[-1]
            if table == remote.VIEW:
                rows = []
                for release in self.data["dataset_release"]:
                    for customer in self.data["bronze_customer_reference"]:
                        for state in self.data["bronze_state_reference"]:
                            if (customer["artifact_id"] == release["customer_artifact_id"] and state["artifact_id"] == release["state_artifact_id"]
                                    and customer["state_code"] == state["state_code"]):
                                rows.append({name: (release.get(name) if name in ("release_id", "reference_date", "revision", "customer_artifact_id", "state_artifact_id")
                                                    else customer[name] if name in ("customer_id", "customer_type", "state_code") else state[name])
                                             for name, _, _ in self.plan["expected"]["columns"][remote.VIEW]})
                return rows
            return copy.deepcopy(self.data[table])
        raise AssertionError("unexpected SQL in transport model")


class DatabricksGeographyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="bdp remote geography ")
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "pilot.sqlite3"
        with closing(local.open_database(self.path)) as con:
            state = local.ingest(con, "states", state_payload(), "2026-12-10", "2026-12-10T12:00:00+00:00")
            customer = local.ingest(con, "customers", (ROOT / "fixtures/customer_reference/2026-01-31_v2.csv").read_bytes(), "2026-01-31")
            local.publish(con, customer["artifact_id"], state["artifact_id"])
        self.bundle = remote.load_snapshot(self.path)
        self.plan = remote.build_plan(self.bundle, "workspace")

    def test_snapshot_readonly_and_plan_deterministic(self):
        before = self.path.read_bytes()
        self.assertEqual(self.plan, remote.build_plan(remote.load_snapshot(self.path), "workspace"))
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(len(self.plan["ddl"]), 6)
        self.assertEqual(self.plan["expected"]["counts"], dict(raw_artifacts=2, states=27, customers=3, releases=1, silver_rows=3))
        self.assertEqual(len(self.plan["stage_merges"]), 5)
        for step in self.plan["stage_merges"]:
            self.assertLess(len(json.dumps(step)), 16000)
        raw = copy.deepcopy(self.plan["expected"]["tables"]["raw_artifact"])
        for row in raw:
            row["payload"] = base64.encodebytes(base64.b64decode(row["payload"])).decode("ascii").replace("\n", "\r\n")
        self.assertEqual(remote.normalize(raw, self.plan["expected"]["columns"]["raw_artifact"]), self.plan["expected"]["tables"]["raw_artifact"])
        with self.assertRaises(ValueError):
            remote.build_plan(self.bundle, "workspace; DROP SCHEMA x")

    def test_reject_scale_and_tampered_snapshot(self):
        missing = Path(self.temp.name) / "absent.sqlite3"
        with self.assertRaises(sqlite3.OperationalError):
            remote.load_snapshot(missing)
        self.assertFalse(missing.exists())
        large = Path(self.temp.name) / "scale.sqlite3"
        with closing(local.open_database(large)) as con:
            scale.run_batch(con, local.make_capture(state_payload(), "2026-12-10T12:00:00+00:00"))
        with self.assertRaises(ValueError):
            remote.load_snapshot(large)
        with closing(local.open_database(self.path)) as con:
            con.execute("UPDATE bronze_customer_reference SET state_code='ZZ' WHERE customer_id='DEMO-001'")
        with self.assertRaises(ValueError):
            remote.load_snapshot(self.path)

    def test_dry_run_never_instantiates_client(self):
        output = Path(self.temp.name) / "plan.json"
        with patch.object(remote.shared, "Client", side_effect=AssertionError("credentials forbidden")), redirect_stdout(io.StringIO()):
            self.assertEqual(remote.main(["--database", str(self.path), "--plan-output", str(output)]), 0)
        self.assertEqual(json.loads(output.read_text(encoding="utf-8"))["plan_sha256"], self.plan["plan_sha256"])

    def test_publish_replay_and_partial_resume(self):
        client = FakeClient(self.plan)
        remote.prepare(client, self.plan)
        client.fail_table = "bronze_customer_reference"
        with self.assertRaises(RuntimeError):
            remote.publish(client, self.plan)
        self.assertEqual(client.data["dataset_release"], [])
        self.assertTrue(all(r["status"] == "pending" for r in client.data["raw_artifact"]))
        client.fail_table = None
        first = remote.publish(client, self.plan)
        before = copy.deepcopy(client.data)
        self.assertEqual(first, remote.publish(client, self.plan))
        self.assertEqual(client.data, before)
        self.assertEqual(first["silver_rows"], 3)

    def test_divergence_and_duplicates_block_mutations(self):
        for duplicate in (False, True):
            with self.subTest(duplicate=duplicate):
                client = FakeClient(self.plan)
                rows = copy.deepcopy(self.plan["expected"]["tables"]["bronze_state_reference"])
                if duplicate:
                    rows.append(copy.deepcopy(rows[0]))
                else:
                    rows[0]["state_name"] = "unexpected"
                client.data["bronze_state_reference"] = rows
                with self.assertRaises(ValueError):
                    remote.publish(client, self.plan)
                self.assertFalse(any(s.startswith(("MERGE", "UPDATE")) for s, _ in client.calls))

    def test_missing_source_after_promotion_blocks_release(self):
        client = FakeClient(self.plan)
        original = client.sql
        def lost_source(statement, values=None):
            reply = original(statement, values)
            if statement.startswith("UPDATE"):
                client.data["raw_artifact"].pop()
            return reply
        with patch.object(client, "sql", side_effect=lost_source), self.assertRaises(ValueError):
            remote.publish(client, self.plan)
        self.assertEqual(client.data["dataset_release"], [])

    def test_unowned_namespace_blocks_ddl(self):
        for foreign, marker in ((True, "1"), (False, "missing")):
            client = FakeClient(self.plan)
            client.foreign, client.marker = foreign, marker
            with self.assertRaises(ValueError):
                remote.prepare(client, self.plan)
            self.assertFalse(any(s.startswith("CREATE") for s, _ in client.calls))

    def test_metadata_drift_blocks_ddl(self):
        for kind in ("format", "columns", "nullability", "view"):
            with self.subTest(kind=kind):
                client = FakeClient(self.plan)
                original = client.sql
                def altered(statement, values=None):
                    rows = original(statement, values)
                    if kind == "format" and "information_schema.tables" in statement:
                        rows[0]["data_source_format"] = "PARQUET"
                    if kind == "columns" and "information_schema.columns" in statement:
                        rows[0]["data_type"] = "WRONG_TYPE"
                    if kind == "nullability" and "information_schema.columns" in statement:
                        rows[0]["is_nullable"] = "UNKNOWN"
                    if kind == "view" and "information_schema.views" in statement:
                        rows[0]["view_definition"] = "SELECT 1"
                    return rows
                with patch.object(client, "sql", side_effect=altered), self.assertRaises(ValueError):
                    remote.prepare(client, self.plan)
                self.assertFalse(any(s.startswith("CREATE") for s, _ in client.calls))

    def test_existing_release_with_missing_sources_is_not_silently_repaired(self):
        client = FakeClient(self.plan)
        remote.publish(client, self.plan)
        client.data["bronze_customer_reference"].pop()
        client.calls.clear()
        with self.assertRaises(ValueError):
            remote.publish(client, self.plan)
        self.assertFalse(any(s.startswith(("MERGE", "UPDATE")) for s, _ in client.calls))

    def test_foreign_output_and_collision_refused(self):
        output = Path(self.temp.name) / "other.json"
        output.write_text('{"unrelated":true}', encoding="utf-8")
        before = output.read_bytes()
        with patch.object(remote.shared, "Client") as client, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(remote.main(["--database", str(self.path), "--plan-output", str(output)]), 1)
            self.assertEqual(remote.main(["--database", str(self.path), "--plan-output", str(self.path)]), 1)
        self.assertEqual(output.read_bytes(), before)
        client.assert_not_called()

    def test_plan_mismatch_prevents_authentication(self):
        with patch.object(remote.shared, "Client") as client, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(remote.main(["--database", str(self.path), "--execute", "--profile", "test", "--host", "https://expected.example", "--warehouse", "existing", "--expected-plan-sha256", "0" * 64]), 1)
        client.assert_not_called()

    def test_simulated_execution_stops_and_failure_does_not_write_report(self):
        client = FakeClient(self.plan)
        output = Path(self.temp.name) / "report.json"
        args = ["--database", str(self.path), "--execute", "--profile", "test", "--host", "https://expected.example", "--warehouse", "existing",
                "--expected-plan-sha256", self.plan["plan_sha256"], "--report-output", str(output)]
        with patch.object(remote.shared, "Client", return_value=client), redirect_stdout(io.StringIO()):
            self.assertEqual(remote.main(args), 0)
        self.assertTrue(client.stopped)
        before = output.read_bytes()
        failed = FakeClient(self.plan)
        failed.fail_table = "bronze_customer_reference"
        with patch.object(remote.shared, "Client", return_value=failed), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(remote.main(args), 1)
        self.assertTrue(failed.stopped)
        self.assertEqual(output.read_bytes(), before)
        cleanup = FakeClient(self.plan)
        with patch.object(remote.shared, "Client", return_value=cleanup), patch.object(cleanup, "stop_if_started", side_effect=RuntimeError("controlled cleanup failure")), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(remote.main(args), 1)
        self.assertEqual(output.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
