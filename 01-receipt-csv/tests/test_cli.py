"""End to end through the command line: replay run, check pass and fail, and the reject demo."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from receipt_csv.cli import main
from receipt_csv.csvsafe import read_rows, write_csv

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def quiet(argv):
    with contextlib.redirect_stdout(io.StringIO()):
        return main(argv)


class CliTests(unittest.TestCase):
    def replay_run(self, tmp: Path) -> Path:
        out = tmp / "receipts.csv"
        code = quiet([
            "run",
            "--input", str(FIXTURES / "receipts"),
            "--replies", str(FIXTURES / "replies"),
            "--out", str(out),
            "--log", str(tmp / "run.log"),
        ])
        self.assertEqual(code, 0)
        return out

    def test_replay_run_then_check_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            out = self.replay_run(tmp)
            code = quiet(["check", "--truth", str(FIXTURES / "truth.json"), "--csv", str(out), "--log", str(tmp / "check.log")])
            rows = read_rows(out)
        self.assertEqual(code, 0)
        self.assertEqual(len(rows), 6)

    def test_check_fails_when_a_row_has_a_wrong_total(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            rows = read_rows(self.replay_run(tmp))
            rows[0]["total"] = "9.99"
            spoiled = tmp / "spoiled.csv"
            write_csv(spoiled, [[r[k] for k in ("source_file", "vendor", "date", "currency", "item_count", "subtotal", "tax", "total")] for r in rows])
            log_path = tmp / "check.log"
            code = quiet(["check", "--truth", str(FIXTURES / "truth.json"), "--csv", str(spoiled), "--log", str(log_path)])
            log = log_path.read_text(encoding="utf-8")
        self.assertEqual(code, 1)
        self.assertIn('"rows_with_wrong_total": ["receipt_01.png"]', log)

    def test_reject_demo_logs_each_reason(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            log_path = tmp / "reject.log"
            code = quiet(["reject-demo", "--dir", str(FIXTURES / "bad_replies"), "--out", str(tmp / "bad.csv"), "--log", str(log_path)])
            log = log_path.read_text(encoding="utf-8")
        self.assertEqual(code, 0)
        self.assertIn("REJECTED 01_total_mismatch.json code=total_mismatch", log)
        self.assertIn("REJECTED 02_not_json.txt code=bad_output", log)
        self.assertIn("ACCEPTED 05_formula_vendor.json", log)


if __name__ == "__main__":
    unittest.main()
