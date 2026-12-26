"""Command-line checks: the saved answers are checked for self-identifying phrases, the replay runs on saved replies, a missing reply stops the run, and the counts refuse an incomplete run."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from self_judges.cli import main as cli_main

ROOT = Path(__file__).resolve().parent.parent
REPLIES = ROOT / "fixtures" / "replies"


def main(argv):
    with contextlib.redirect_stdout(io.StringIO()):
        return cli_main(argv)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def replay(self, replies=REPLIES):
        return main(["replay", "--replies", str(replies), "--out", str(self.root / "out"), "--log", str(self.root / "replay.log")])

    def test_blinding_leaves_out_the_one_question_with_a_phrase(self):
        out = self.root / "blinding.json"
        self.assertEqual(main(["blinding", "--answers", str(REPLIES / "answers"), "--out", str(out)]), 0)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["excluded"], ["q8"])

    def test_replay_judges_seven_questions_in_both_orders(self):
        self.assertEqual(self.replay(), 0)
        judgments = json.loads((self.root / "out" / "judgments.json").read_text(encoding="utf-8"))
        self.assertEqual(judgments["status"], "complete")
        self.assertEqual(judgments["questions"], ["q1", "q2", "q3", "q4", "q5", "q6", "q7"])
        self.assertEqual(len(judgments["rows"]), 28)

    def test_analyze_counts_add_up_per_judge(self):
        self.replay()
        out = self.root / "counts.json"
        self.assertEqual(main(["analyze", "--judgments", str(self.root / "out" / "judgments.json"), "--out", str(out)]), 0)
        counts = json.loads(out.read_text(encoding="utf-8"))
        for judge in ("alpha", "beta"):
            self.assertEqual(sum(counts["per_judge"][judge]["counts"].values()), 7)

    def test_replay_stops_at_a_missing_reply(self):
        empty = self.root / "empty"
        empty.mkdir()
        self.assertEqual(self.replay(empty), 1)
        judgments = json.loads((self.root / "out" / "judgments.json").read_text(encoding="utf-8"))
        self.assertEqual(judgments["status"], "stopped")
        self.assertEqual(judgments["stopped_at"], "answer:alpha:q1")

    def test_analyze_refuses_a_run_that_did_not_complete(self):
        path = self.root / "judgments.json"
        path.write_text(json.dumps({"status": "stopped", "stopped_at": "answer:alpha:q1", "questions": [], "excluded": [], "rows": []}), encoding="utf-8")
        self.assertEqual(main(["analyze", "--judgments", str(path), "--out", str(self.root / "counts.json")]), 2)


if __name__ == "__main__":
    unittest.main()
