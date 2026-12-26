"""Command-line checks: the saved replies are replayed into tests and scored, a missing reply stops the run, and the ASCII rule rejects the one non-ASCII case."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from plant_check.cli import main


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def quiet(self, argv):
        with contextlib.redirect_stdout(io.StringIO()):
            return main(argv)

    def test_replay_writes_tests_and_scores_all_nine_bugs(self):
        out = self.dir / "out"
        self.assertEqual(self.quiet(["replay", "--out", str(out), "--log", str(self.dir / "replay.log")]), 0)
        results = json.loads((out / "results.json").read_text(encoding="utf-8"))
        self.assertEqual(results["summary"]["reference_passed"], 3)
        self.assertEqual(results["summary"]["valid_kills"], 9)

    def test_replay_stops_at_a_missing_reply(self):
        empty = self.dir / "empty"
        empty.mkdir()
        out = self.dir / "out"
        self.assertEqual(self.quiet(["replay", "--replies", str(empty), "--out", str(out), "--log", str(self.dir / "replay.log")]), 1)
        self.assertFalse((out / "results.json").exists())

    def test_the_ascii_rule_rejects_the_one_unicode_case(self):
        out = self.dir / "ascii"
        self.assertEqual(self.quiet(["rescore", "--rule", "ascii", "--out", str(out)]), 0)
        cases = json.loads((out / "cases" / "slugify.json").read_text(encoding="utf-8"))
        self.assertEqual(len(cases["accepted"]), 7)
        self.assertEqual(len(cases["rejected"]), 1)

    def test_rescore_refuses_a_saved_reply_that_is_not_json(self):
        replies = self.dir / "replies"
        replies.mkdir()
        (replies / "slugify.txt").write_text("Here are the tests.", encoding="utf-8")
        self.assertEqual(self.quiet(["rescore", "--replies", str(replies), "--out", str(self.dir / "out")]), 2)


if __name__ == "__main__":
    unittest.main()
