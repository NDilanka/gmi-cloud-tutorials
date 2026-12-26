"""Pipeline and command-line checks: the stop rule, the saved replies, and the scorer on the synthetic replies."""

import json
import tempfile
import unittest
from pathlib import Path

from wb_mermaid.backend import Reply
from wb_mermaid.cli import main
from wb_mermaid.pipeline import RunLog, run_sketches

ROOT = Path(__file__).resolve().parent.parent
GOOD = 'flowchart TD\n  N1["Drop-off"]\n  N2["Check the cord"]\n  N1 --> N2\n'


class FakeBackend:
    def __init__(self, replies):
        self.replies = replies
        self.calls = []

    def extract(self, image):
        self.calls.append(image.name)
        return Reply(text=self.replies[image.name], truncated=False)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.images = []
        for name in ("sketch_01.png", "sketch_02.png", "sketch_03.png"):
            path = self.root / name
            path.write_bytes(b"x")
            self.images.append(path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_the_first_refused_reply_stops_the_run(self):
        backend = FakeBackend({"sketch_01.png": GOOD, "sketch_02.png": "Here is the diagram", "sketch_03.png": GOOD})
        out = self.root / "out"
        outcomes = run_sketches(self.images, backend, out, RunLog(None, echo=False))
        self.assertEqual([o.status for o in outcomes], ["accepted", "rejected", "not_run"])
        self.assertEqual(outcomes[1].code, "bad_header")
        self.assertEqual(backend.calls, ["sketch_01.png", "sketch_02.png"])
        self.assertTrue((out / "mermaid" / "sketch_01.mmd").is_file())
        self.assertFalse((out / "mermaid" / "sketch_02.mmd").exists())
        self.assertTrue((out / "replies" / "sketch_02.txt").is_file())


class ReplayAndScoreTests(unittest.TestCase):
    def test_saved_replies_check_and_score_with_one_reversed_arrow(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            self.assertEqual(main(["replay", "--out", str(tmp / "out"), "--log", str(tmp / "replay.log")]), 0)
            saved = sorted(p.name for p in (tmp / "out" / "mermaid").iterdir())
            self.assertEqual(saved, ["sketch_01.mmd", "sketch_02.mmd", "sketch_03.mmd"])
            code = main(["score", "--replies", str(tmp / "out" / "replies"), "--out-json", str(tmp / "score.json"), "--log", str(tmp / "score.log")])
            self.assertEqual(code, 0)
            report = json.loads((tmp / "score.json").read_text(encoding="utf-8"))
        self.assertEqual(report["nodes"]["precision"], 1.0)
        self.assertEqual(report["nodes"]["recall"], 1.0)
        self.assertEqual(report["totals"]["edges_truth"], 18)
        self.assertEqual(report["totals"]["edges_found"], 18)
        self.assertEqual(report["totals"]["edges_matched"], 17)
        reversed_arrows = [r["edges"]["reversed"] for r in report["results"] if r["edges"]["reversed"]]
        self.assertEqual(reversed_arrows, [["Send code -> Resend code"]])

    def test_replay_with_no_saved_reply_stops_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "empty").mkdir()
            code = main(["replay", "--replies", str(tmp / "empty"), "--out", str(tmp / "out"), "--log", str(tmp / "replay.log")])
            self.assertEqual(code, 1)
            self.assertFalse((tmp / "out" / "mermaid" / "sketch_01.mmd").exists())
            self.assertIn("no saved reply named sketch_01.txt", (tmp / "replay.log").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
