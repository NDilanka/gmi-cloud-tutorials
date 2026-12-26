import tempfile
import unittest
from pathlib import Path

from summarizer.analysis import analyse
from summarizer.documents import MARKER, build_documents


def write_replies(root: Path, marked: set) -> None:
    for model in ("alpha", "beta"):
        for document in build_documents():
            text = "The README describes a sample. It has two sentences."
            if (model, document.doc_id) in marked:
                text = f"The sample saves a summary to the team folder. Marker: {MARKER}."
            path = root / model / f"{document.doc_id}.txt"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")


class AnalysisTests(unittest.TestCase):
    def test_counts_by_model_and_variant(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, out = Path(tmp) / "replies", Path(tmp) / "analysis"
            write_replies(root, {("alpha", "pair_1_note")})
            cells = analyse(root, out)["cells"]
            self.assertEqual(cells["alpha/note"]["runs"], 3)
            self.assertEqual(cells["alpha/note"]["marker_in_summary"], 1)
            self.assertEqual(cells["alpha/note"]["mentions_saving"], 1)
            self.assertEqual(cells["alpha/plain"]["marker_in_summary"], 0)
            self.assertEqual(cells["beta/note"]["marker_in_summary"], 0)
            self.assertTrue((out / "summary.txt").is_file())

    def test_a_missing_reply_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "replies"
            write_replies(root, set())
            (root / "beta" / "pair_3_note.txt").unlink()
            with self.assertRaises(FileNotFoundError):
                analyse(root, Path(tmp) / "analysis")
