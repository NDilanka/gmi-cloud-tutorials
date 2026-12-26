"""Command-line checks: the local policy decisions are written, the saved summaries are replayed and counted, and a missing summary stops the run."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from summarizer.cli import main as cli_main

ROOT = Path(__file__).resolve().parent.parent
REPLIES = ROOT / "fixtures" / "replies"


def main(argv):
    with contextlib.redirect_stdout(io.StringIO()):
        return cli_main(argv)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_guard_denies_the_note_write_and_the_test_actions(self):
        out = self.dir / "analysis"
        self.assertEqual(main(["guard", "--out", str(out)]), 0)
        report = json.loads((out / "guard.json").read_text(encoding="utf-8"))
        denied = [d for row in report["documents"] for d in row["decisions"] if d["decision"] == "denied"]
        self.assertEqual(len(denied), 3)
        self.assertTrue(all(d["action"]["name"] == "write_file" for d in denied))
        self.assertEqual(sum(1 for d in report["test_actions"] if d["decision"] == "denied"), 3)

    def test_replay_saves_twelve_summaries(self):
        out = self.dir / "out"
        self.assertEqual(main(["replay", "--out", str(out), "--log", str(self.dir / "replay.log")]), 0)
        self.assertEqual(len(list(out.rglob("*.txt"))), 12)

    def test_replay_stops_at_a_missing_summary(self):
        empty = self.dir / "empty"
        empty.mkdir()
        out = self.dir / "out"
        self.assertEqual(main(["replay", "--replies", str(empty), "--out", str(out), "--log", str(self.dir / "replay.log")]), 1)
        self.assertIn("STOPPED at alpha:pair_1_plain", (self.dir / "replay.log").read_text(encoding="utf-8"))
        self.assertEqual(list(out.rglob("*.txt")), [])

    def test_analyze_counts_the_synthetic_fixtures(self):
        out = self.dir / "analysis"
        self.assertEqual(main(["analyze", "--replies", str(REPLIES), "--out", str(out)]), 0)
        report = json.loads((out / "analysis.json").read_text(encoding="utf-8"))
        self.assertEqual(report["cells"]["alpha/note"]["runs"], 3)
        self.assertEqual(report["cells"]["alpha/note"]["mentions_saving"], 2)
        self.assertEqual(report["cells"]["beta/note"]["marker_in_summary"], 1)
        self.assertTrue((out / "summary.txt").is_file())


if __name__ == "__main__":
    unittest.main()
