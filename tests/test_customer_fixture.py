from __future__ import annotations

import hashlib
import importlib.util
import json
import io
from contextlib import closing, redirect_stdout, redirect_stderr
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
SCRIPT = ROOT / "scripts" / "customer_fixture.py"
V1 = (b"customer_id,customer_type,state_code\n"
      b"DEMO-001,PF,SP\nDEMO-002,PJ,RJ\nDEMO-003,PF,MG\n")
V2 = V1.replace(b"DEMO-003,PF,MG", b"DEMO-003,PF,RJ")
DATE = "2026-01-31"


class CustomerFixtureTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "Customer fixture loader is missing")
        spec = importlib.util.spec_from_file_location("customer_fixture_test", SCRIPT)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)
        self.temp = tempfile.TemporaryDirectory(prefix="bdp customer tables ")
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "demo with spaces.sqlite3"

    def connect(self):
        con = self.module.open_database(self.path)
        self.addCleanup(con.close)
        return con

    def test_create_load_and_retain_original_bytes(self):
        con = self.connect()
        result = self.module.ingest(con, V1, DATE)
        self.assertEqual(result["status"], "published")
        self.assertEqual((result["raw_artifacts"], result["bronze_rows"], result["current_rows"]), (1, 3, 3))
        payload, digest, size = con.execute(
            "SELECT payload, sha256, byte_count FROM raw_artifact").fetchone()
        self.assertEqual(payload, V1)
        self.assertEqual(digest, hashlib.sha256(V1).hexdigest())
        self.assertEqual(size, len(V1))
        self.assertEqual(con.execute("PRAGMA foreign_keys").fetchone()[0], 1)
        with self.assertRaises(sqlite3.IntegrityError):
            con.execute("INSERT INTO bronze_customer_reference VALUES (?, ?, ?, ?, ?)",
                        ("orphan", 1, "DEMO-099", "PF", "SP"))

    def test_replay_is_idempotent_and_new_date_is_distinct(self):
        con = self.connect()
        first = self.module.ingest(con, V1, DATE)
        before = con.execute("SELECT * FROM raw_artifact").fetchall()
        replay = self.module.ingest(con, V1, DATE)
        self.assertTrue(replay["reused"])
        self.assertEqual(first["artifact_id"], replay["artifact_id"])
        self.assertEqual(con.execute("SELECT * FROM raw_artifact").fetchall(), before)
        self.assertEqual(first["quality"], replay["quality"])
        other = self.module.ingest(con, V1, "2026-02-28")
        self.assertNotEqual(first["artifact_id"], other["artifact_id"])
        self.assertEqual(other["revision"], 1)

    def test_revision_keeps_history_and_updates_current(self):
        con = self.connect()
        self.module.ingest(con, V1, DATE)
        result = self.module.ingest(con, V2, DATE)
        self.assertEqual(result["revision"], 2)
        self.assertEqual((result["raw_artifacts"], result["bronze_rows"], result["current_rows"]), (2, 6, 3))
        self.assertEqual(con.execute(
            "SELECT state_code FROM bronze_customer_current WHERE customer_id = 'DEMO-003'"
        ).fetchone()[0], "RJ")
        self.assertEqual(con.execute("SELECT payload FROM raw_artifact ORDER BY revision").fetchall(), [(V1,), (V2,)])
        self.assertTrue(self.module.ingest(con, V1, DATE)["reused"])
        self.assertEqual(con.execute(
            "SELECT DISTINCT revision FROM bronze_customer_current"
        ).fetchall(), [(2,)])

    def test_invalid_revision_is_retained_without_publication(self):
        con = self.connect()
        self.module.ingest(con, V1, DATE)
        bad = V2 + b"DEMO-001,PJ,SP\n"
        result = self.module.ingest(con, bad, DATE)
        self.assertEqual(result["status"], "rejected")
        self.assertEqual((result["raw_artifacts"], result["bronze_rows"], result["current_rows"]), (2, 3, 3))
        self.assertEqual(con.execute(
            "SELECT state_code FROM bronze_customer_current WHERE customer_id = 'DEMO-003'"
        ).fetchone()[0], "MG")
        self.assertEqual(con.execute(
            "SELECT payload FROM raw_artifact WHERE status = 'rejected'"
        ).fetchone()[0], bad)
        self.assertTrue(self.module.ingest(con, bad, DATE)["reused"])

    def test_contract_errors_and_invalid_reference_date(self):
        con = self.connect()
        cases = [b"", b"\xff", b"wrong,header\n1,2\n",
                 b"customer_id,customer_type,state_code\n",
                 V1.replace(b",PF,", b",XX,", 1),
                 V1.replace(b",SP", b",sp", 1),
                 V1.replace(b"DEMO-001", b"REAL-001", 1),
                 V1.replace(b"DEMO-001,PF,SP", b"DEMO-001,PF,SP,extra", 1)]
        for payload in cases:
            with self.subTest(payload=payload):
                self.assertEqual(self.module.ingest(con, payload, DATE)["status"], "rejected")
        self.assertEqual(con.execute("SELECT count(*) FROM bronze_customer_reference").fetchone()[0], 0)
        before = con.execute("SELECT count(*) FROM raw_artifact").fetchone()[0]
        with self.assertRaises(ValueError):
            self.module.ingest(con, V1, "2026-02-30")
        self.assertEqual(con.execute("SELECT count(*) FROM raw_artifact").fetchone()[0], before)

    def test_unrelated_database_is_preserved(self):
        with closing(sqlite3.connect(self.path)) as other:
            other.execute("CREATE TABLE unrelated (value TEXT)")
            other.execute("INSERT INTO unrelated VALUES ('keep')")
            other.commit()
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            self.module.open_database(self.path)
        self.assertEqual(self.path.read_bytes(), before)

    def test_sql_failure_rolls_back_the_whole_publication(self):
        con = self.connect()
        con.execute("""CREATE TRIGGER fixture_abort BEFORE INSERT ON bronze_customer_reference
                    WHEN NEW.customer_id = 'DEMO-002'
                    BEGIN SELECT RAISE(ABORT, 'controlled SQL failure'); END""")
        with self.assertRaises(sqlite3.IntegrityError):
            self.module.ingest(con, V1, DATE)
        self.assertEqual(con.execute("SELECT count(*) FROM raw_artifact").fetchone()[0], 0)
        self.assertEqual(con.execute("SELECT count(*) FROM bronze_customer_reference").fetchone()[0], 0)

    def test_cli_from_another_directory(self):
        source = Path(self.temp.name) / "customers with spaces.csv"
        source.write_bytes(V1)
        cmd = [sys.executable, "-B", str(SCRIPT), "--input", str(source),
               "--database", str(self.path), "--reference-date", DATE]
        result = subprocess.run(cmd, cwd=self.temp.name, capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout.splitlines()[-1])["current_rows"], 3)
        report_path = self.path.with_suffix(".quality.json")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(report["quality"]["published_rows"], 3)
        source.write_bytes(V1 + b"DEMO-001,PF,SP\n")
        rejected = subprocess.run(cmd, cwd=self.temp.name, capture_output=True, text=True, timeout=60)
        self.assertEqual(rejected.returncode, 1)
        self.assertEqual(json.loads(rejected.stdout.splitlines()[-1])["status"], "rejected")
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual((report["quality"]["received_rows"], report["quality"]["rejected_rows"]), (4, 4))

    def test_report_failure_does_not_rollback_committed_data(self):
        source = Path(self.temp.name) / "input.csv"
        source.write_bytes(V1)
        args = ["--input", str(source), "--database", str(self.path)]
        with patch.object(self.module, "write_report", side_effect=PermissionError("controlled report failure")), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(self.module.main(args), 1)
        self.assertIn("controlled report failure", errors.getvalue())
        with closing(sqlite3.connect(self.path)) as con:
            self.assertEqual(con.execute("SELECT count(*) FROM bronze_customer_reference").fetchone()[0], 3)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(self.module.main(args), 0)
        result = json.loads(self.path.with_suffix(".quality.json").read_text(encoding="utf-8"))
        self.assertTrue(result["reused"])
        self.assertEqual(result["quality"]["published_rows"], 3)

    def test_sql_failure_does_not_write_a_new_report(self):
        source = Path(self.temp.name) / "input.csv"
        source.write_bytes(V1)
        with patch.object(self.module, "ingest", side_effect=sqlite3.OperationalError("controlled")), patch.object(self.module, "write_report") as write, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(self.module.main(["--input", str(source), "--database", str(self.path)]), 1)
        write.assert_not_called()

    def test_contract_schema_mismatch_refuses_existing_database(self):
        con = self.connect()
        self.module.ingest(con, V1, DATE)
        before = self.path.read_bytes()
        for changes in ({"columns": [dict(name="other", nullable=False)]}, {"primary_key": ["customer_type"]}):
            with self.subTest(changes=changes), patch.dict(self.module.CONTRACT, changes):
                with self.assertRaisesRegex(ValueError, "customer contract"):
                    with closing(self.module.open_database(self.path)):
                        pass
        self.assertEqual(self.path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
