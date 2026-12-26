"""Command-line checks: the check, the replay of saved replies, the diff, and the refusals for the disposable copy and the score."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from docs_doctor.cli import main as cli_main

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "fixtures" / "docs"


def main(argv):
    with contextlib.redirect_stdout(io.StringIO()):
        return cli_main(argv)


class CliTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def replay(self, replies=None):
        args = ["replay", "--docs", str(DOCS), "--out", str(self.root / "out"), "--log", str(self.root / "replay.log")]
        if replies is not None:
            args += ["--replies", str(replies)]
        return main(args)

    def test_check_lists_the_six_broken_links(self):
        out = self.root / "check.json"
        self.assertEqual(main(["check", "--docs", str(DOCS), "--out", str(out)]), 0)
        self.assertEqual(json.loads(out.read_text(encoding="utf-8"))["broken"], 6)

    def test_replay_accepts_every_saved_reply_and_writes_the_diff(self):
        self.assertEqual(self.replay(), 0)
        picks = json.loads((self.root / "out" / "picks.json").read_text(encoding="utf-8"))
        self.assertEqual([p["status"] for p in picks], ["accepted"] * 6)
        self.assertTrue((self.root / "out" / "proposed.patch").read_text(encoding="utf-8").startswith("--- a/"))

    def test_replay_stops_at_a_missing_reply(self):
        empty = self.root / "empty"
        empty.mkdir()
        self.assertEqual(self.replay(empty), 1)
        picks = json.loads((self.root / "out" / "picks.json").read_text(encoding="utf-8"))
        self.assertEqual(picks[0]["status"], "error")
        self.assertEqual([p["status"] for p in picks[1:]], ["not_run"] * 5)

    def test_a_dry_run_fix_writes_no_copy(self):
        self.replay()
        code = main(["fix", "--picks", str(self.root / "out" / "picks.json"), "--docs", str(DOCS), "--out", str(self.root / "out")])
        self.assertEqual(code, 0)
        self.assertFalse((self.root / "out" / "disposable").exists())

    def test_apply_refuses_a_target_outside_the_disposable_area(self):
        self.replay()
        code = main(["fix", "--picks", str(self.root / "out" / "picks.json"), "--docs", str(DOCS), "--out", str(self.root / "out"),
                     "--apply", "--target", str(self.root / "elsewhere")])
        self.assertEqual(code, 2)

    def test_score_refuses_when_there_is_no_disposable_copy(self):
        code = main(["score", "--picks", str(self.root / "picks.json"), "--target", str(self.root / "none"),
                     "--out-json", str(self.root / "score.json"), "--log", str(self.root / "score.log")])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
