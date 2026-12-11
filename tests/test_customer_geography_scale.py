from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import customer_geography as pilot
import customer_geography_scale as scale
from test_customer_geography import state_payload

CAPTURED = "2026-12-10T12:00:00+00:00"
SEED = (ROOT / "fixtures/customer_reference/2026-01-31_v2.csv").read_bytes()


class ScaleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="bdp scale ")
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "scale with spaces.sqlite3"
        self.con = pilot.open_database(self.path)
        self.addCleanup(self.con.close)
        self.capture = pilot.make_capture(state_payload(), CAPTURED)

    def test_generation_preserves_seed_order_and_distribution(self):
        states = pilot.parse_states(state_payload())
        payload = scale.generate_customers(states)
        self.assertEqual(payload, scale.generate_customers(list(reversed(states))))
        self.assertNotIn(b"\r", payload)
        rows = pilot.customer.parse_customers(payload)
        self.assertEqual(rows[:3], pilot.customer.parse_customers(SEED))
        self.assertEqual([r[0] for r in rows], [f"DEMO-{i:03d}" for i in range(1, 301)])
        self.assertEqual(rows[3], ("DEMO-004", "PJ", states[0][1]))
        self.assertEqual(Counter(r[2] for r in rows[3:]), {state[1]: 11 for state in states})
        for number, row in enumerate(rows[3:], 4):
            self.assertEqual(row[1], "PF" if number % 2 else "PJ")
        with self.assertRaises(ValueError):
            scale.generate_customers(states, seed_payload=SEED.replace(b",SP", b",RJ"))

    def test_three_references_and_replay_are_exact(self):
        first = scale.run_batch(self.con, self.capture)
        replay = scale.run_batch(self.con, self.capture)
        self.assertEqual(first["counts"], dict(raw_artifacts=4, states=27, bronze_customers=900, releases=3, silver_rows=900, distinct_customers=300))
        self.assertEqual([r["reference_date"] for r in first["references"]], ["2026-01-31", "2026-02-28", "2026-03-31"])
        self.assertEqual([r["release_id"] for r in first["references"]], [r["release_id"] for r in replay["references"]])
        self.assertTrue(all(r["reused"] for r in replay["references"]))
        self.assertTrue(all(r["silver_published_rows"] == 300 for r in replay["references"]))
        artifacts = self.con.execute("SELECT artifact_id,sha256,payload FROM raw_artifact WHERE source_url IS NULL").fetchall()
        self.assertEqual(len({a[0] for a in artifacts}), 3)
        self.assertEqual(len({a[1] for a in artifacts}), 1)
        for artifact in artifacts:
            self.assertEqual(hashlib.sha256(artifact[2]).hexdigest(), artifact[1])
        self.assertEqual(self.con.execute("PRAGMA foreign_key_check").fetchall(), [])
        self.assertEqual(self.con.execute("PRAGMA integrity_check").fetchone()[0], "ok")

    def test_failure_in_february_keeps_january_and_retry_recovers(self):
        self.con.execute("CREATE TRIGGER controlled BEFORE INSERT ON dataset_release WHEN NEW.reference_date='2026-02-28' BEGIN SELECT RAISE(ABORT,'controlled'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            scale.run_batch(self.con, self.capture)
        rows = self.con.execute("SELECT reference_date,release_id FROM dataset_release").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0][0], "2026-01-31")
        january_id = rows[0][1]
        self.assertEqual(self.con.execute("SELECT count(*) FROM silver_customer_geography").fetchone()[0], 300)
        self.con.execute("DROP TRIGGER controlled")
        recovered = scale.run_batch(self.con, self.capture)
        self.assertEqual(recovered["counts"]["silver_rows"], 900)
        self.assertEqual(recovered["references"][0]["release_id"], january_id)
        self.assertEqual([r["reused"] for r in recovered["references"]], [True, False, False])

    def test_snapshot_change_is_refused_before_mutating_batch(self):
        scale.run_batch(self.con, self.capture)
        before = self.path.read_bytes()
        changed = pilot.make_capture(state_payload(), "2026-12-11T12:00:00+00:00")
        with self.assertRaises(ValueError):
            scale.run_batch(self.con, changed)
        self.assertEqual(self.path.read_bytes(), before)

    def test_pilot_a_is_not_reused_as_scale_database(self):
        states = pilot.ingest(self.con, "states", state_payload(), CAPTURED[:10], CAPTURED)
        customer = pilot.ingest(self.con, "customers", SEED, "2026-01-31")
        pilot.publish(self.con, customer["artifact_id"], states["artifact_id"])
        before = self.path.read_bytes()
        with self.assertRaises(ValueError):
            scale.run_batch(self.con, self.capture)
        self.assertEqual(self.path.read_bytes(), before)

    def test_missing_cache_and_path_collision_never_fetch_or_create_database(self):
        absent = Path(self.temp.name) / "absent.json"
        new_db = Path(self.temp.name) / "not-created.db"
        with patch.object(pilot, "urlopen", side_effect=AssertionError("network forbidden")), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(scale.main(["--database", str(new_db), "--states-snapshot", str(absent)]), 1)
            self.assertEqual(scale.main(["--database", str(absent), "--states-snapshot", str(absent)]), 1)
        self.assertFalse(new_db.exists())
        self.assertFalse(absent.exists())

    def test_cli_offline_outside_root_and_foreign_report_preservation(self):
        cache = Path(self.temp.name) / "capture.json"
        pilot.write_report(cache, self.capture)
        args = [sys.executable, "-B", str(ROOT / "scripts/customer_geography_scale.py"), "--database", str(self.path), "--states-snapshot", str(cache)]
        for reused in (False, True):
            run = subprocess.run(args, cwd=self.temp.name, capture_output=True, text=True, timeout=45)
            self.assertEqual(run.returncode, 0, run.stdout + run.stderr)
            report = json.loads(run.stdout.splitlines()[-1])
            self.assertEqual(report["counts"]["silver_rows"], 900)
            self.assertTrue(all(r["reused"] == reused for r in report["references"]))
        report_path = self.path.with_suffix(".quality.json")
        report_path.write_text('{"unrelated":true}', encoding="utf-8")
        before = report_path.read_bytes()
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(scale.main(["--database", str(self.path), "--states-snapshot", str(cache)]), 1)
        self.assertEqual(report_path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
