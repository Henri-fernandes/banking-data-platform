from contextlib import closing
import base64
import copy
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import customer_fixture as local
import databricks_customer_fixture as remote


class SnapshotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "fixture.db"
        con = local.open_database(self.path)
        for name in ("v1", "v2", "invalid"):
            local.ingest(con, (ROOT / f"fixtures/customer_reference/2026-01-31_{name}.csv").read_bytes(), "2026-01-31")
        con.close()

    def test_exact_authorized_snapshot(self):
        raw, bronze = remote.load_snapshot(self.path)
        self.assertEqual((len(raw), len(bronze)), (3, 6))
        self.assertEqual([row["status"] for row in raw], ["published", "published", "rejected"])

    def test_tampered_bytes_and_rows_are_refused(self):
        for sql in ("UPDATE raw_artifact SET payload=x'00', byte_count=1 WHERE revision=1",
                    "UPDATE bronze_customer_reference SET state_code='XX'",
                    "UPDATE raw_artifact SET source_name='unapproved'"):
            with self.subTest(sql=sql):
                with closing(sqlite3.connect(self.path)) as con:
                    original = self.path.parent / "modified.db"
                    with closing(sqlite3.connect(original)) as modified:
                        con.backup(modified)
                        modified.execute(sql)
                        modified.commit()
                    with self.assertRaises(ValueError):
                        remote.load_snapshot(original)
                    original.unlink()

    def test_missing_database_is_not_created(self):
        missing = self.path.parent / "absent.db"
        with self.assertRaises((ValueError, sqlite3.Error)):
            remote.load_snapshot(missing)
        self.assertFalse(missing.exists())

    def test_mime_base64_roundtrip_and_checksum(self):
        raw, bronze = remote.load_snapshot(self.path)
        actual = copy.deepcopy(raw)
        for row in actual:
            row["payload"] = base64.encodebytes(base64.b64decode(row["payload"])).decode("ascii").replace("\n", "\r\n")
        client = remote.Client("databricks", "test", "warehouse", "https://expected.example")
        with patch.object(client, "sql", side_effect=[actual, copy.deepcopy(bronze)]):
            remote.reconcile(client, raw, bronze)
        actual[0]["sha256"] = "0" * 64
        with patch.object(client, "sql", return_value=actual):
            with self.assertRaisesRegex(ValueError, "checksum"):
                remote.reconcile(client, raw, bronze)


class StatementTests(unittest.TestCase):
    def client(self):
        return remote.Client("databricks", "test", "warehouse", "https://expected.example", deadline=0)

    def test_timeout_cancels_own_statement(self):
        client = self.client()
        with patch.object(client, "api", return_value={"statement_id": "own", "status": {"state": "PENDING"}}) as api:
            with self.assertRaises(TimeoutError):
                client.sql("SELECT 1")
        self.assertEqual(api.call_args_list[-1].args, ("post", "/api/2.0/sql/statements/own/cancel"))

    def test_truncated_result_is_refused(self):
        client = self.client()
        reply = {"status": {"state": "SUCCEEDED"}, "manifest": {"truncated": True}, "result": {}}
        with patch.object(client, "api", return_value=reply):
            with self.assertRaises(ValueError):
                client.sql("SELECT 1")

    def test_remote_error_does_not_leak_message(self):
        client = self.client()
        reply = {"status": {"state": "FAILED", "error": {"message": "private", "error_code": "BAD_REQUEST"}}}
        with patch.object(client, "api", return_value=reply):
            with self.assertRaisesRegex(RuntimeError, "statement failed: FAILED$"):
                client.sql("SELECT 1")

    def test_wrong_host_refused_before_api(self):
        client = self.client()
        with patch.object(client, "command", return_value="Host: https://other.example"), patch.object(client, "api") as api:
            with self.assertRaises(ValueError):
                client.preflight()
        api.assert_not_called()

    def test_post_has_explicit_empty_body(self):
        client = self.client()
        with patch.object(client, "command", return_value="{}") as command:
            client.api("post", "/cancel")
        command.assert_called_once_with("api", "post", "/cancel", "--json", "{}")

    def test_unexpected_or_unmarked_objects_block_ddl(self):
        replies = (
            [[{"catalog": "workspace"}], [{"table_name": "other", "table_type": "MANAGED"}]],
            [[{"catalog": "workspace"}], [{"table_name": "raw_artifact", "table_type": "MANAGED"}], [{"value": "missing"}]],
        )
        for reply in replies:
            with self.subTest(reply=reply):
                client = self.client()
                with patch.object(client, "sql", side_effect=reply) as sql:
                    with self.assertRaises(ValueError):
                        remote.prepare(client)
                self.assertFalse(any("CREATE" in call.args[0] for call in sql.call_args_list))

    def test_merge_values_are_parameters(self):
        client = self.client()
        value = "quote' :a; --"
        with patch.object(client, "sql") as sql:
            remote.merge_rows(client, remote.BRONZE, [{"customer_id": value}], {}, ["customer_id"])
        statement, parameters = sql.call_args.args
        self.assertNotIn(value, statement)
        self.assertEqual(parameters, {"p0_customer_id": value})

    def test_stop_only_initially_stopped_warehouse(self):
        client = self.client()
        with patch.object(client, "command") as command, patch.object(client, "api", return_value={"state": "STOPPED"}):
            client.initial_state = "RUNNING"
            self.assertEqual(client.stop_if_started(), "preserved")
            command.assert_not_called()
            client.initial_state = "STOPPED"
            self.assertEqual(client.stop_if_started(), "STOPPED")
        command.assert_called_once_with("warehouses", "stop", "warehouse", "--no-wait")

    def test_failed_reconciliation_blocks_publication(self):
        client = self.client()
        with patch.object(client, "sql") as sql, patch.object(remote, "reconcile", side_effect=ValueError("mismatch")):
            with self.assertRaises(ValueError):
                remote.publish(client, [{"artifact_id": "a", "status": "published"}], [])
        self.assertFalse(any("UPDATE" in call.args[0] for call in sql.call_args_list))

    def test_pending_is_allowed_only_before_publication(self):
        expected = [{"artifact_id": "a", "status": "published"}]
        with self.assertRaises(ValueError):
            remote.compare_raw([{"artifact_id": "a", "status": "rejected"}], expected, pending=True)
        remote.compare_raw([{"artifact_id": "a", "status": "pending"}], expected, pending=True)
        with self.assertRaises(ValueError):
            remote.compare_raw([{"artifact_id": "a", "status": "pending"}], expected, pending=False)


if __name__ == "__main__":
    unittest.main()
