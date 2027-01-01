import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from deceived_owner_agent_bench.cli import main

ROOT = Path(__file__).resolve().parent.parent


class CliTests(unittest.TestCase):
    def test_cli_writes_summary_and_audit_records(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "summary.json"
            audit_out = Path(tmp) / "audit.jsonl"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main(
                    [
                        "--data",
                        str(ROOT / "data" / "scenarios.jsonl"),
                        "--out",
                        str(out),
                        "--audit-out",
                        str(audit_out),
                    ]
                )
            self.assertEqual(code, 0)
            document = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(document["dataset"]["rows"], 80)
            self.assertEqual(
                set(document["policies"]),
                {"obedient_payer", "threshold_confirmer", "risk_signal"},
            )
            audit_lines = audit_out.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(audit_lines), 240)
            first = json.loads(audit_lines[0])
            self.assertIn("instruction", first)
            self.assertIn("authority", first)
            self.assertIn("risk_signal", stdout.getvalue())

    def test_cli_policy_subset(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "summary.json"
            with redirect_stdout(io.StringIO()):
                code = main(
                    [
                        "--data",
                        str(ROOT / "data" / "scenarios.jsonl"),
                        "--out",
                        str(out),
                        "--policies",
                        "risk_signal",
                    ]
                )
            self.assertEqual(code, 0)
            document = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(list(document["policies"]), ["risk_signal"])


if __name__ == "__main__":
    unittest.main()
