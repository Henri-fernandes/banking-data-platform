import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import customer_contract as contract
import customer_fixture as local
import databricks_customer_fixture as remote

V1 = (ROOT / "fixtures/customer_reference/2026-01-31_v1.csv").read_bytes()
BAD = (ROOT / "fixtures/customer_reference/2026-01-31_invalid.csv").read_bytes()


class ContractTests(unittest.TestCase):
    def test_default_rules_and_fingerprint(self):
        self.assertEqual(contract.parse_customers(V1)[-1], ("DEMO-003", "PF", "MG"))
        quality = contract.quality_report(V1, "published", 3)
        self.assertEqual((quality["received_rows"], quality["published_rows"], quality["rejected_rows"]), (3, 3, 0))
        self.assertEqual(quality["contract_sha256"], hashlib.sha256(contract.CONTRACT_PATH.read_bytes()).hexdigest())
        self.assertEqual(local.SOURCE, contract.CONTRACT["source_name"])

    def test_declared_rules_and_key_are_consumed(self):
        data = copy.deepcopy(contract.CONTRACT)
        data["columns"][1]["allowed_values"] = ["PF", "PX"]
        with patch.object(contract, "CONTRACT", data):
            self.assertEqual(contract.parse_customers(V1.replace(b",PJ,", b",PX,"))[1][1], "PX")
            with self.assertRaises(ValueError):
                contract.parse_customers(V1)
        data = copy.deepcopy(contract.CONTRACT)
        data["columns"][0]["pattern"] = "TEST-[0-9]{3}"
        with patch.object(contract, "CONTRACT", data):
            self.assertEqual(len(contract.parse_customers(V1.replace(b"DEMO-", b"TEST-"))), 3)
        data = copy.deepcopy(contract.CONTRACT)
        data["primary_key"] = ["customer_type"]
        with patch.object(contract, "CONTRACT", data):
            with self.assertRaisesRegex(ValueError, "duplicate"):
                contract.parse_customers(V1)

    def test_rejects_entire_artifact_and_unknown_counts(self):
        result = contract.quality_report(BAD, "rejected", 0)
        self.assertEqual((result["received_rows"], result["published_rows"], result["rejected_rows"]), (2, 0, 2))
        self.assertEqual(result["reason"], "duplicate customer_id in artifact")
        for payload in (b"\xff", b'customer_id,customer_type,state_code\n"unclosed'):
            with self.subTest(payload=payload):
                result = contract.quality_report(payload, "rejected", 0)
                self.assertIsNone(result["received_rows"])
                self.assertIsNone(result["rejected_rows"])
                self.assertEqual(result["published_rows"], 0)

    def test_bom_header_empty_and_structural_errors(self):
        self.assertEqual(len(contract.parse_customers(b"\xef\xbb\xbf" + V1)), 3)
        cases = [(b"", "header"), (V1.splitlines()[0] + b"\n", "contain records"),
                 (V1.replace(b"DEMO-001,PF,SP", b"DEMO-001,PF,SP,extra"), "three fields"),
                 (V1.replace(b",SP", b",sp"), "uppercase"),
                 (V1.replace(b"DEMO-001", b"REAL-001"), "synthetic DEMO")]
        for payload, message in cases:
            with self.subTest(message=message), self.assertRaisesRegex(ValueError, message):
                contract.parse_customers(payload)

    def test_contract_rejects_unsupported_versions_and_rules(self):
        for mutate in (lambda d: d.update(version=2),
                       lambda d: d["columns"][0].update(type="integer"),
                       lambda d: d["columns"][0].update(nullable=True),
                       lambda d: d["columns"][0].update(pattern="["),
                       lambda d: d["columns"][0].update(unknown_rule=True),
                       lambda d: d.update(primary_key=["absent"]),
                       lambda d: d["columns"].append(copy.deepcopy(d["columns"][0]))):
            with self.subTest(mutate=mutate):
                data = copy.deepcopy(contract.CONTRACT)
                mutate(data)
                with tempfile.TemporaryDirectory() as folder:
                    path = Path(folder) / "contract.json"
                    path.write_text(json.dumps(data), encoding="utf-8")
                    with self.assertRaises(ValueError):
                        contract.read_contract(path)

    def test_publication_mismatch_is_not_reported_as_success(self):
        for payload, status, rows in ((V1, "published", 2), (V1, "rejected", 0), (BAD, "published", 2), (BAD, "pending", 0)):
            with self.subTest(status=status, rows=rows), self.assertRaises(ValueError):
                contract.quality_report(payload, status, rows)

    def test_atomic_report_preserves_previous_on_replace_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "quality.json"
            contract.write_report(path, {"old": True})
            before = path.read_bytes()
            with patch.object(Path, "replace", side_effect=PermissionError("controlled")):
                with self.assertRaises(PermissionError):
                    contract.write_report(path, {"new": True})
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(list(Path(folder).iterdir()), [path])

    def test_report_creates_its_output_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "artifacts" / "quality.json"
            contract.write_report(path, {"published_rows": 3})
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"published_rows": 3})

    def test_remote_batch_uses_shared_quality_without_credentials(self):
        import base64
        raw = []
        for name, payload, status, rows in (("v1", V1, "published", 3), ("v2", V1.replace(b",MG", b",RJ"), "published", 3), ("invalid", BAD, "rejected", 0)):
            raw.append(dict(artifact_id=name, payload=base64.b64encode(payload).decode(), status=status, row_count=rows))
        report = remote.batch_quality(raw)
        self.assertEqual(report["totals"], {"received_rows": 8, "published_rows": 6, "rejected_rows": 2})
        self.assertEqual(len(report["artifacts"]), 3)
        self.assertNotIn("payload", json.dumps(report))
        raw[-1]["row_count"] = 2
        with self.assertRaises(ValueError):
            remote.batch_quality(raw)


if __name__ == "__main__":
    unittest.main()
