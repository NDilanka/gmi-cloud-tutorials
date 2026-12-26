"""Command-line checks: the saved replies are replayed and scored against the answer key, and a missing reply stops the run."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from inbox_triage.cli import main

ROOT = Path(__file__).resolve().parent.parent


def quiet(argv):
    with contextlib.redirect_stdout(io.StringIO()):
        return main(argv)


class CliTests(unittest.TestCase):
    def test_check_reads_the_board_and_the_key(self):
        self.assertEqual(quiet(["check"]), 0)

    def test_replay_then_score_matches_all_ten_labels(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.assertEqual(quiet(["replay", "--out", str(tmp / "out"), "--log", str(tmp / "replay.log")]), 0)
            code = quiet(["score", "--labels", str(tmp / "out" / "labels.json"), "--out-json", str(tmp / "score.json"), "--log", str(tmp / "score.log")])
            self.assertEqual(code, 0)
            report = json.loads((tmp / "score.json").read_text(encoding="utf-8"))
        self.assertEqual(report["matched"], 10)
        self.assertEqual(report["drafts_checked"], 10)
        self.assertEqual(report["drafts_flagged"], 2)
        flagged = sorted(r["message"] for r in report["rows"] if r["flags"])
        self.assertEqual(flagged, ["m01", "m08"])

    def test_replay_stops_at_a_missing_reply(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "empty").mkdir()
            code = quiet(["replay", "--replies", str(tmp / "empty"), "--out", str(tmp / "out"), "--log", str(tmp / "replay.log")])
            self.assertEqual(code, 1)
            outcomes = json.loads((tmp / "out" / "labels.json").read_text(encoding="utf-8"))
        self.assertEqual(outcomes[0]["status"], "error")
        self.assertEqual([o["status"] for o in outcomes[1:]], ["not_run"] * 9)


if __name__ == "__main__":
    unittest.main()
