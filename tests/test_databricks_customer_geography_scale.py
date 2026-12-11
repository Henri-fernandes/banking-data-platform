from contextlib import closing, redirect_stdout, redirect_stderr
import copy
import io
import json
from pathlib import Path
import re
import sqlite3
import subprocess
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
from test_databricks_customer_geography import FakeClient


class PagedClient(FakeClient):
    """Model transport/MERGE; execute ORDER BY/LIMIT/OFFSET in real SQLite, not Spark."""
    def __init__(self, plan):
        super().__init__(plan)
        self.pages = []

    def sql(self, statement, values=None):
        if statement.startswith("SELECT") and " OFFSET " in statement:
            select, suffix = statement.split(" ORDER BY ", 1)
            table = select.split(" FROM ", 1)[1].split(".")[-1]
            if f".{self.plan['schema']}." not in select:
                raise AssertionError("query escaped the selected cohort namespace")
            rows = super().sql(select, values)
            columns = [name for name, _, _ in self.plan["expected"]["columns"][table]]
            with closing(sqlite3.connect(":memory:")) as con:
                con.row_factory = sqlite3.Row
                con.execute(f"CREATE TABLE data ({','.join(columns)})")
                con.executemany(f"INSERT INTO data VALUES ({','.join('?' for _ in columns)})",
                                [[row[name] for name in columns] for row in rows])
                result = [dict(row) for row in con.execute("SELECT * FROM data ORDER BY " + suffix)]
            limit, offset = map(int, re.search(r"LIMIT (\d+) OFFSET (\d+)$", suffix).groups())
            self.pages.append((table, len(result), limit, offset))
            return result
        return super().sql(statement, values)


class DatabricksScaleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="bdp scale preparation ")
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "scale.sqlite3"
        with closing(local.open_database(self.path)) as con:
            scale.run_batch(con, local.make_capture(state_payload(), "2026-12-10T12:00:00+00:00"))

    def plan(self):
        return remote.build_plan(remote.load_snapshot(self.path, cohort="scale"))

    def test_scale_snapshot_and_plan(self):
        before = self.path.read_bytes()
        plan = self.plan()
        self.assertEqual(self.path.read_bytes(), before)
        self.assertEqual(plan, self.plan())
        self.assertEqual(plan["cohort"], "scale")
        self.assertEqual(plan["schema"], "bdp_customer_scale")
        counts = plan["expected"]["counts"]
        self.assertEqual(counts, dict(raw_artifacts=4, states=27, customers=900, releases=3, silver_rows=900, distinct_customers=300))
        self.assertEqual(len(plan["stage_merges"]), 97)
        self.assertEqual(len(plan["promote"]["parameters"]), 4)
        self.assertEqual(len(plan["release_merge"]["parameters"]), 3 * 8)
        self.assertEqual(plan["expected"]["generator"]["config_sha256"], local.digest(scale.CONFIG_BYTES))
        self.assertTrue(all("bdp_customer_pilot" not in step for step in plan["ddl"]))
        for step in [*plan["stage_merges"], plan["release_merge"]]:
            request = dict(warehouse_id="existing", statement=step["statement"], wait_timeout="0s", disposition="INLINE",
                           format="JSON_ARRAY", row_limit=50, byte_limit=20000, catalog="workspace",
                           parameters=[dict(name=k, value=v) for k, v in step["parameters"].items()])
            command = subprocess.list2cmdline(["C:/existing/databricks.exe", "api", "post", "/api/2.0/sql/statements",
                                              "--json", json.dumps(request, separators=(",", ":")), "--profile", "test"])
            self.assertLess(len(command), 24000)

    def test_reject_pilot_unknown_cohort_and_tampered_scale(self):
        with self.assertRaises(ValueError):
            remote.load_snapshot(self.path)
        with self.assertRaises(ValueError):
            remote.load_snapshot(self.path, cohort="unknown")
        original = self.path.read_bytes()
        for sql in ("DELETE FROM bronze_customer_reference WHERE row_number=300",
                    "UPDATE bronze_customer_reference SET state_code='ZZ' WHERE row_number=300",
                    "UPDATE dataset_release SET reference_date='2026-04-30' WHERE reference_date='2026-03-31'",
                    "UPDATE raw_artifact SET status='rejected',error_message='tampered' WHERE source_name='public.ibge.states.v1'"):
            with self.subTest(sql=sql):
                self.path.write_bytes(original)
                with closing(sqlite3.connect(self.path)) as con:
                    con.execute(sql)
                    con.commit()
                with self.assertRaises(ValueError):
                    remote.load_snapshot(self.path, cohort="scale")

    def test_prepare_is_offline_and_outputs_are_separate(self):
        output = Path(self.temp.name) / "plan.json"
        with patch.object(remote.shared, "Client", side_effect=AssertionError("credentials forbidden")), redirect_stdout(io.StringIO()):
            self.assertEqual(remote.main(["--cohort", "scale", "--database", str(self.path), "--plan-output", str(output)]), 0)
        plan = json.loads(output.read_text(encoding="utf-8"))
        self.assertEqual(plan["schema"], "bdp_customer_scale")
        self.assertEqual(plan["plan_sha256"], self.plan()["plan_sha256"])
        before = output.read_bytes()
        self.assertGreater(len(before), local.MAX_BYTES * 2)
        with patch.object(remote.shared, "Client", side_effect=AssertionError("credentials forbidden")), redirect_stdout(io.StringIO()):
            self.assertEqual(remote.main(["--cohort", "scale", "--database", str(self.path), "--plan-output", str(output)]), 0)
        self.assertEqual(output.read_bytes(), before)
        output.write_text(json.dumps(dict(pipeline_id=remote.PIPELINE_ID)), encoding="utf-8")
        before = output.read_bytes()
        with redirect_stderr(io.StringIO()):
            self.assertEqual(remote.main(["--cohort", "scale", "--database", str(self.path), "--plan-output", str(output)]), 1)
        self.assertEqual(output.read_bytes(), before)

    def test_oversized_local_plan_refused_before_authentication(self):
        output = Path(self.temp.name) / "oversized.json"
        output.write_text(json.dumps(dict(pipeline_id="prepared.databricks.customer_geography_scale.v1", padding="x" * (2 * 1024 * 1024))), encoding="utf-8")
        before = output.read_bytes()
        with patch.object(remote.shared, "Client") as factory, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(remote.main(["--cohort", "scale", "--database", str(self.path), "--plan-output", str(output)]), 1)
        factory.assert_not_called()
        self.assertEqual(output.read_bytes(), before)

    def test_paginated_read_full_roundtrip_and_readonly_replay(self):
        plan = self.plan()
        client = PagedClient(plan)
        remote.prepare(client, plan)
        counts = remote.publish(client, plan)
        self.assertEqual(counts["silver_rows"], 900)
        for table in (*remote.TABLES, remote.VIEW):
            expected = plan["expected"]["view"] if table == remote.VIEW else plan["expected"]["tables"][table]
            self.assertEqual(sorted(map(local.canonical, remote.read_table(client, plan, table))), sorted(map(local.canonical, expected)))
        self.assertTrue(any(t == remote.VIEW and offset >= 875 for t, _, _, offset in client.pages))
        self.assertTrue(all(size <= limit <= 25 for _, size, limit, _ in client.pages))
        self.assertTrue(all(limit == 1 for table, _, limit, _ in client.pages if table == "raw_artifact"))
        client.calls.clear()
        before = copy.deepcopy(client.data)
        self.assertEqual(remote.publish(client, plan), counts)
        self.assertEqual(client.data, before)
        self.assertFalse(any(s.startswith(("MERGE", "UPDATE")) for s, _ in client.calls))

    def test_duplicate_or_missing_row_beyond_first_page_refused(self):
        plan = self.plan()
        client = PagedClient(plan)
        remote.publish(client, plan)
        baseline = copy.deepcopy(client.data)
        for mode in ("duplicate", "extra", "missing"):
            with self.subTest(mode=mode):
                client.data = copy.deepcopy(baseline)
                rows = client.data["bronze_customer_reference"]
                if mode == "duplicate":
                    rows[299] = copy.deepcopy(rows[298])
                elif mode == "extra":
                    rows.append(copy.deepcopy(rows[298]))
                else:
                    rows.pop()
                client.calls.clear()
                with self.assertRaises(ValueError):
                    remote.publish(client, plan)
                self.assertFalse(any(s.startswith(("MERGE", "UPDATE")) for s, _ in client.calls))

    def test_oversized_page_refused(self):
        plan = self.plan()
        client = PagedClient(plan)
        client.data = copy.deepcopy(plan["expected"]["tables"])
        original = client.sql
        def ignored_limit(statement, values=None):
            if " OFFSET " in statement and statement.endswith("OFFSET 0"):
                return copy.deepcopy(client.data["bronze_customer_reference"][:26])
            return original(statement, values)
        with patch.object(client, "sql", side_effect=ignored_limit), self.assertRaises(ValueError):
            remote.read_table(client, plan, "bronze_customer_reference")

    def test_partial_load_resume_and_partial_release_refused(self):
        plan = self.plan()
        client = PagedClient(plan)
        client.fail_table = "bronze_customer_reference"
        with self.assertRaises(RuntimeError):
            remote.publish(client, plan)
        self.assertEqual(client.data["dataset_release"], [])
        self.assertTrue(all(r["status"] == "pending" for r in client.data["raw_artifact"]))
        client.fail_table = None
        self.assertEqual(remote.publish(client, plan)["releases"], 3)
        client.data["dataset_release"].pop()
        client.calls.clear()
        with self.assertRaises(ValueError):
            remote.publish(client, plan)
        self.assertFalse(any(s.startswith(("MERGE", "UPDATE")) for s, _ in client.calls))

    def test_execute_guard_and_simulated_cleanup_report(self):
        plan = self.plan()
        output = Path(self.temp.name) / "report.json"
        args = ["--cohort", "scale", "--database", str(self.path), "--execute", "--profile", "test", "--host", "https://expected.example",
                "--warehouse", "existing", "--report-output", str(output), "--expected-plan-sha256", "0" * 64]
        with patch.object(remote.shared, "Client") as factory, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(remote.main(args), 1)
        factory.assert_not_called()
        args[-1] = plan["plan_sha256"]
        client = PagedClient(plan)
        with patch.object(remote.shared, "Client", return_value=client), redirect_stdout(io.StringIO()):
            self.assertEqual(remote.main(args), 0)
        self.assertTrue(client.stopped)
        before = output.read_bytes()
        failed = PagedClient(plan)
        failed.fail_table = "bronze_customer_reference"
        with patch.object(remote.shared, "Client", return_value=failed), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(remote.main(args), 1)
        self.assertTrue(failed.stopped)
        self.assertEqual(output.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
