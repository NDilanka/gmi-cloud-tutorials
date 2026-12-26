"""Pipeline checks: the demo replies, the bad replies, and what happens on backend errors or budget stops."""

import tempfile
import unittest
from pathlib import Path

from receipt_csv.backends import BackendError, BudgetExceeded, ReplayBackend
from receipt_csv.csvsafe import read_rows
from receipt_csv.evaluate import evaluate
from receipt_csv.pipeline import IMAGE_SUFFIXES, RunLog, image_sources, process_text, run_batch

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"
EXPECTED_BAD = {
    "01_total_mismatch.json": "total_mismatch",
    "02_not_json.txt": "bad_output",
    "03_missing_tax.json": "schema",
    "04_bad_date.json": "schema",
    "05_formula_vendor.json": "accepted",
    "06_extra_field.json": "schema",
}
GOOD_TEXT = (FIXTURES / "replies" / "receipt_01.json").read_text(encoding="utf-8")


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_six_replays_match_the_answer_key(self):
        images = sorted(p for p in (FIXTURES / "receipts").iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)
        self.assertEqual(len(images), 6)
        out = self.tmp / "receipts.csv"
        summary, _ = run_batch(
            "test-replay",
            image_sources(images, ReplayBackend(FIXTURES / "replies")),
            out,
            RunLog(None, echo=False),
        )
        self.assertEqual(summary["accepted"], 6)
        self.assertEqual(summary["csv_rows"], 6)
        report = evaluate(FIXTURES / "truth.json", out)
        self.assertTrue(report["passed"], report)
        self.assertEqual(report["exact_total_matches"], 6)
        self.assertEqual(report["rows_with_wrong_total"], [])

    def test_each_bad_reply_gets_its_expected_result(self):
        for name, expected in EXPECTED_BAD.items():
            with self.subTest(name=name):
                outcome = process_text(name, (FIXTURES / "bad_replies" / name).read_text(encoding="utf-8"))
                if expected == "accepted":
                    self.assertEqual(outcome.status, "accepted")
                else:
                    self.assertEqual((outcome.status, outcome.code), ("rejected", expected))

    def test_bad_replies_write_only_the_formula_row_and_escape_it(self):
        sources = [
            (name, lambda name=name: (FIXTURES / "bad_replies" / name).read_text(encoding="utf-8"))
            for name in sorted(EXPECTED_BAD)
        ]
        out = self.tmp / "bad_pass.csv"
        summary, _ = run_batch("test-bad", sources, out, RunLog(None, echo=False))
        self.assertEqual(summary["accepted"], 1)
        self.assertEqual(summary["rejected"], 5)
        rows = read_rows(out)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["vendor"].startswith("'=HYPERLINK"))

    def test_backend_error_is_logged_and_the_run_continues(self):
        def broken():
            raise BackendError("the model answered HTTP 500 for receipt_02.png")

        sources = [
            ("receipt_01.png", lambda: GOOD_TEXT),
            ("receipt_02.png", broken),
            ("receipt_03.png", lambda: GOOD_TEXT),
        ]
        log_path = self.tmp / "run.log"
        summary, outcomes = run_batch("test-error", sources, self.tmp / "e.csv", RunLog(log_path, echo=False))
        self.assertEqual((summary["accepted"], summary["rejected"]), (2, 1))
        self.assertEqual(outcomes[1].code, "backend_error")
        self.assertIn("SUMMARY accepted=2 rejected=1 not_run=0 csv_rows=2", log_path.read_text(encoding="utf-8"))

    def test_budget_stop_leaves_later_receipts_unsent(self):
        sent = []

        def over_budget():
            raise BudgetExceeded("call limit of 1 reached")

        def later():
            sent.append("receipt_03.png")
            return GOOD_TEXT

        sources = [("receipt_01.png", lambda: GOOD_TEXT), ("receipt_02.png", over_budget), ("receipt_03.png", later)]
        summary, outcomes = run_batch("test-budget", sources, self.tmp / "b.csv", RunLog(None, echo=False))
        self.assertEqual(sent, [])
        self.assertEqual([o.status for o in outcomes], ["accepted", "not_run", "not_run"])
        self.assertEqual(summary["csv_rows"], 1)


if __name__ == "__main__":
    unittest.main()
