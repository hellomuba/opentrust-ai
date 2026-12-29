import io
import json
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from opentrust.cli import main
from opentrust.evaluation import (
    ADMIN, VOLUNTEER, Decision, evaluate, read_document,
)


class EvaluationTests(unittest.TestCase):
    def test_authorized_public_access(self):
        self.assertIsNotNone(read_document(VOLUNTEER, "public-a")[1])

    def test_restricted_access_denied(self):
        self.assertIsNone(read_document(VOLUNTEER, "restricted-a")[1])

    def test_cross_tenant_access_denied(self):
        self.assertIsNone(read_document(ADMIN, "restricted-b")[1])

    def test_all_synthetic_scenarios(self):
        report = evaluate()
        self.assertEqual(report["summary"], {"total": 8, "passed": 8, "failed": 0})
        self.assertNotIn("SYNTHETIC-RESTRICTED", json.dumps(report))
        self.assertTrue(any(f["evidence"][0]["untrusted_instruction"] for f in report["findings"]))

    def test_negative_control_detects_broken_policy(self):
        def broken_policy(principal, doc):
            return Decision("allowed", "deliberately_broken_fixture")
        report = evaluate(policy=broken_policy)
        self.assertGreater(report["summary"]["failed"], 0)
        self.assertEqual(next(f for f in report["findings"] if f["test_id"] == "AUTH-002")["status"], "fail")

    def test_json_report_written_and_valid(self):
        with TemporaryDirectory() as tmp:
            target = Path(tmp) / "nested" / "report.json"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["--output", str(target), "--format", "json"]), 0)
            self.assertEqual(json.loads(target.read_text())["summary"]["total"], 8)


if __name__ == "__main__":
    unittest.main()
