from contextlib import closing
import copy
import gzip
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

V1 = (ROOT / "fixtures/customer_reference/2026-01-31_v1.csv").read_bytes()
V2 = (ROOT / "fixtures/customer_reference/2026-01-31_v2.csv").read_bytes()
BAD = (ROOT / "fixtures/customer_reference/2026-01-31_invalid.csv").read_bytes()
DATE = "2026-01-31"
CAPTURED = "2026-12-10T12:00:00+00:00"


def state_payload():
    # Synthetic catalogue, not a redistributed IBGE response.
    codes = ["A" + chr(65 + i) for i in range(24)] + ["SP", "RJ", "MG"]
    return json.dumps([dict(id=i + 1, sigla=code, nome=f"UF de teste {code}",
                            regiao=dict(id=i % 5 + 1, nome=f"Regiao de teste {i % 5 + 1}"))
                       for i, code in enumerate(codes)], ensure_ascii=False).encode("utf-8")


class Response(io.BytesIO):
    def __init__(self, payload, encoding="identity"):
        super().__init__(payload)
        self.headers = {"Content-Encoding": encoding}
        self.status = 200

    def geturl(self):
        return pilot.STATE_CONTRACT["source_url"]


class GeographyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="bdp geography ")
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "pilot with spaces.sqlite3"
        self.con = pilot.open_database(self.path)
        self.addCleanup(self.con.close)
        self.states = state_payload()

    def ingest(self, customers=V2, states=None, captured=CAPTURED):
        state = pilot.ingest(self.con, "states", self.states if states is None else states, captured[:10], captured)
        customer = pilot.ingest(self.con, "customers", customers, DATE)
        return customer, state

    def current(self):
        return self.con.execute("SELECT max(revision) FROM dataset_release WHERE reference_date=?", (DATE,)).fetchone()[0]

    def test_create_publish_exact_join_and_lineage(self):
        customer, state = self.ingest()
        result = pilot.publish(self.con, customer["artifact_id"], state["artifact_id"])
        self.assertEqual((result["status"], result["silver_published_rows"]), ("published", 3))
        rows = self.con.execute("SELECT customer_id,state_code,state_name FROM silver_customer_geography ORDER BY customer_id").fetchall()
        self.assertEqual([tuple(r) for r in rows], [("DEMO-001", "SP", "UF de teste SP"), ("DEMO-002", "RJ", "UF de teste RJ"), ("DEMO-003", "RJ", "UF de teste RJ")])
        raw = self.con.execute("SELECT payload,source_url FROM raw_artifact WHERE artifact_id=?", (state["artifact_id"],)).fetchone()
        self.assertEqual(raw[0], self.states)
        self.assertEqual(raw[1], pilot.STATE_CONTRACT["source_url"])
        self.assertEqual(self.con.execute("PRAGMA integrity_check").fetchone()[0], "ok")
        self.assertEqual(self.con.execute("PRAGMA foreign_key_check").fetchall(), [])
        with self.assertRaises(sqlite3.IntegrityError):
            self.con.execute("INSERT INTO bronze_customer_reference VALUES ('orphan',1,'DEMO-099','PF','SP')")

    def test_replay_correction_and_old_pair_do_not_revert_current(self):
        first, state = self.ingest(V1)
        original = pilot.publish(self.con, first["artifact_id"], state["artifact_id"])
        second = pilot.ingest(self.con, "customers", V2, DATE)
        corrected = pilot.publish(self.con, second["artifact_id"], state["artifact_id"])
        replay = pilot.publish(self.con, first["artifact_id"], state["artifact_id"])
        self.assertTrue(replay["reused"])
        self.assertEqual(replay["release_id"], original["release_id"])
        self.assertEqual(corrected["revision"], 2)
        self.assertEqual(self.current(), 2)
        self.assertEqual(self.con.execute("SELECT count(*) FROM silver_customer_geography").fetchone()[0], 6)

    def test_new_snapshot_pins_old_release_and_stale_customer_is_refused(self):
        first, state = self.ingest(V1)
        original = pilot.publish(self.con, first["artifact_id"], state["artifact_id"])
        second = pilot.ingest(self.con, "customers", V2, DATE)
        pilot.publish(self.con, second["artifact_id"], state["artifact_id"])
        changed = json.loads(self.states)
        changed[-3]["nome"] = "Novo nome de teste"
        new = pilot.ingest(self.con, "states", json.dumps(changed).encode(), "2026-12-11", "2026-12-11T12:00:00+00:00")
        refused = pilot.publish(self.con, first["artifact_id"], new["artifact_id"])
        self.assertEqual(refused["status"], "rejected")
        self.assertEqual(self.current(), 2)
        pilot.publish(self.con, second["artifact_id"], new["artifact_id"])
        old = self.con.execute("SELECT DISTINCT state_name FROM silver_customer_geography WHERE release_id=? AND state_code='SP'", (original["release_id"],)).fetchone()[0]
        self.assertEqual(old, "UF de teste SP")
        self.assertEqual(self.current(), 3)

    def test_unknown_uf_refuses_silver_but_keeps_valid_bronze(self):
        customer, state = self.ingest()
        pilot.publish(self.con, customer["artifact_id"], state["artifact_id"])
        unknown = pilot.ingest(self.con, "customers", V2.replace(b",SP", b",ZZ"), DATE)
        result = pilot.publish(self.con, unknown["artifact_id"], state["artifact_id"])
        self.assertEqual(unknown["status"], "published")
        self.assertEqual((result["status"], result["silver_candidate_rows"], result["silver_published_rows"], result["silver_withheld_rows"]), ("rejected", 3, 0, 3))
        self.assertEqual(self.current(), 1)

    def test_duplicate_customer_and_invalid_states_remain_raw_only(self):
        customer, state = self.ingest(BAD, b"not json")
        self.assertEqual((customer["status"], state["status"]), ("rejected", "rejected"))
        self.assertEqual(pilot.publish(self.con, customer["artifact_id"], state["artifact_id"])["status"], "rejected")
        self.assertEqual(self.con.execute("SELECT count(*) FROM dataset_release").fetchone()[0], 0)
        self.assertEqual(self.con.execute("SELECT count(*) FROM bronze_state_reference").fetchone()[0], 0)

    def test_state_validation_rejects_count_duplicates_types_and_regions(self):
        original = json.loads(self.states)
        cases = [original[:-1], {}]
        for field, value in (("id", True), ("sigla", "sp"), ("nome", "")):
            changed = copy.deepcopy(original)
            changed[0][field] = value
            cases.append(changed)
        changed = copy.deepcopy(original)
        changed[1]["sigla"] = changed[0]["sigla"]
        cases.append(changed)
        changed = copy.deepcopy(original)
        changed[0]["regiao"]["nome"] = "Inconsistente"
        cases.append(changed)
        for value in cases:
            with self.subTest(value=type(value).__name__), self.assertRaises(ValueError):
                pilot.parse_states(json.dumps(value).encode())

    def test_tampering_blocks_publication(self):
        customer, state = self.ingest()
        self.con.execute("UPDATE bronze_customer_reference SET state_code='AA' WHERE customer_id='DEMO-001'")
        with self.assertRaises(ValueError):
            pilot.publish(self.con, customer["artifact_id"], state["artifact_id"])
        self.assertIsNone(self.current())

    def test_changed_release_pointer_is_not_accepted_by_row_count_alone(self):
        customer, state = self.ingest()
        release = pilot.publish(self.con, customer["artifact_id"], state["artifact_id"])
        changed = json.loads(self.states)
        changed[-3]["nome"] = "Outro nome"
        new = pilot.ingest(self.con, "states", json.dumps(changed).encode(), "2026-12-11", "2026-12-11T12:00:00+00:00")
        self.con.execute("UPDATE dataset_release SET state_artifact_id=? WHERE release_id=?", (new["artifact_id"], release["release_id"]))
        with self.assertRaises(ValueError):
            pilot.publish(self.con, customer["artifact_id"], state["artifact_id"])

    def test_wrong_release_output_rolls_back_even_with_same_row_count(self):
        customer, state = self.ingest()
        for assignment in ("reference_date='2026-02-28'", "contract_manifest='[]'"):
            with self.subTest(assignment=assignment):
                self.con.execute(f"CREATE TRIGGER controlled AFTER INSERT ON dataset_release BEGIN UPDATE dataset_release SET {assignment} WHERE release_id=NEW.release_id; END")
                with self.assertRaises(ValueError):
                    pilot.publish(self.con, customer["artifact_id"], state["artifact_id"])
                self.assertEqual(self.con.execute("SELECT count(*) FROM dataset_release").fetchone()[0], 0)
                self.con.execute("DROP TRIGGER controlled")

    def test_sql_failure_rolls_back_release_and_retry_recovers(self):
        customer, state = self.ingest()
        self.con.execute("CREATE TRIGGER controlled BEFORE INSERT ON dataset_release BEGIN SELECT RAISE(ABORT,'controlled'); END")
        with self.assertRaises(sqlite3.IntegrityError):
            pilot.publish(self.con, customer["artifact_id"], state["artifact_id"])
        self.assertIsNone(self.current())
        self.con.execute("DROP TRIGGER controlled")
        self.assertEqual(pilot.publish(self.con, customer["artifact_id"], state["artifact_id"])["status"], "published")

    def test_unrelated_database_and_capture_date_mismatch_refused(self):
        other = Path(self.temp.name) / "other.db"
        with closing(sqlite3.connect(other)) as con:
            con.execute("CREATE TABLE unrelated (value TEXT)")
        before = other.read_bytes()
        with self.assertRaises(ValueError):
            with closing(pilot.open_database(other)):
                pass
        self.assertEqual(before, other.read_bytes())
        with self.assertRaises(ValueError):
            pilot.ingest(self.con, "states", self.states, DATE, CAPTURED)

    def test_capture_gzip_limits_and_hash(self):
        with patch.object(pilot, "urlopen", return_value=Response(gzip.compress(self.states), "gzip")) as request:
            capture = pilot.fetch_states()
        self.assertEqual(pilot.capture_payload(capture), self.states)
        self.assertEqual(request.call_args.kwargs["timeout"], 20)
        for body, encoding in ((b"x" * (pilot.MAX_BYTES + 1), "identity"), (gzip.compress(b"x" * (pilot.MAX_BYTES + 1)), "gzip")):
            with patch.object(pilot, "urlopen", return_value=Response(body, encoding)), self.assertRaises(ValueError):
                pilot.fetch_states()
        capture["sha256"] = "0" * 64
        with self.assertRaises(ValueError):
            pilot.capture_payload(capture)
        with patch.object(pilot, "urlopen", return_value=Response(b"broken", "gzip")), self.assertRaisesRegex(ValueError, "gzip"):
            pilot.fetch_states()

    def test_cli_offline_replay_and_unavailable_refresh_preserve_release(self):
        capture_path = Path(self.temp.name) / "states.json"
        pilot.write_report(capture_path, pilot.make_capture(self.states, CAPTURED))
        args = [sys.executable, "-B", str(ROOT / "scripts/customer_geography.py"), "--database", str(self.path), "--states-snapshot", str(capture_path)]
        for reused in (False, True):
            r = subprocess.run(args, cwd=self.temp.name, capture_output=True, text=True, timeout=45)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            result = json.loads(r.stdout.splitlines()[-1])
            self.assertEqual(result["publication"]["reused"], reused)
            self.assertEqual(result["latest_release"]["current_rows"], 3)
        report = self.path.with_suffix(".quality.json")
        before = report.read_bytes()
        cli = ["--database", str(self.path), "--states-snapshot", str(capture_path), "--refresh-states"]
        from contextlib import redirect_stdout, redirect_stderr
        with patch.object(pilot, "fetch_states", side_effect=OSError("controlled unavailable")), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(pilot.main(cli), 1)
        self.assertEqual(report.read_bytes(), before)
        self.assertEqual(self.current(), 1)

    def test_cli_refuses_capture_collision_and_foreign_capture_without_writing(self):
        from contextlib import redirect_stdout, redirect_stderr
        foreign = Path(self.temp.name) / "foreign.json"
        foreign.write_bytes(b'{"unrelated":"keep"}')
        for capture_path in (self.path, foreign):
            before = capture_path.read_bytes()
            with patch.object(pilot, "fetch_states", return_value=pilot.make_capture(self.states, CAPTURED)) as fetch, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(pilot.main(["--database", str(self.path), "--states-snapshot", str(capture_path), "--refresh-states"]), 1)
            self.assertEqual(capture_path.read_bytes(), before)
            fetch.assert_not_called()
        report_path = self.path.with_suffix(".quality.json")
        report_path.write_text('["unrelated"]', encoding="utf-8")
        with patch.object(pilot, "fetch_states") as fetch, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(pilot.main(["--database", str(self.path), "--states-snapshot", str(Path(self.temp.name) / "absent.json")]), 1)
        self.assertEqual(report_path.read_text(encoding="utf-8"), '["unrelated"]')
        fetch.assert_not_called()

    def test_invalid_refresh_keeps_valid_cache_and_previous_release(self):
        from contextlib import redirect_stdout, redirect_stderr
        customer, state = self.ingest()
        pilot.publish(self.con, customer["artifact_id"], state["artifact_id"])
        cache = Path(self.temp.name) / "capture.json"
        pilot.write_report(cache, pilot.make_capture(self.states, CAPTURED))
        before = cache.read_bytes()
        invalid = pilot.make_capture(b'[]', CAPTURED)
        with patch.object(pilot, "fetch_states", return_value=invalid), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(pilot.main(["--database", str(self.path), "--states-snapshot", str(cache), "--refresh-states"]), 1)
        self.assertEqual(cache.read_bytes(), before)
        self.assertEqual(self.current(), 1)
        report = json.loads(self.path.with_suffix(".quality.json").read_text(encoding="utf-8"))
        self.assertEqual(report["state_artifact"]["status"], "rejected")
        self.assertEqual(report["latest_release"]["current_rows"], 3)


if __name__ == "__main__":
    unittest.main()
