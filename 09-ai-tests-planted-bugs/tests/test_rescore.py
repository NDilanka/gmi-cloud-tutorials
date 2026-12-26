import tempfile
import unittest
from pathlib import Path

from plant_check.cases import check_case, parse_reply
from plant_check.harness import run_candidate
from plant_check.rescore import rescore

ROOT = Path(__file__).resolve().parent.parent
REPLIES = ROOT / "fixtures" / "replies"
UNICODE_CASE = {"args": ["Café au lait"], "expected": "caf-au-lait"}


class SavedReplyTests(unittest.TestCase):
    def test_the_saved_reply_holds_the_unicode_case(self):
        raw = parse_reply((REPLIES / "slugify.txt").read_text(encoding="utf-8"))
        self.assertEqual(len(raw), 8)
        self.assertIn(UNICODE_CASE, raw)

    def test_the_printable_rule_accepts_the_unicode_case(self):
        self.assertEqual(check_case("slugify", UNICODE_CASE), UNICODE_CASE)

    def test_the_ascii_rule_refuses_the_unicode_case(self):
        with self.assertRaises(ValueError):
            check_case("slugify", UNICODE_CASE, rule="ascii")

    def test_control_and_surrogate_characters_are_refused(self):
        for text in ["a\nb", "a\x07b", "a\u200bb", "a\ud800b"]:
            with self.subTest(text=ascii(text)), self.assertRaises(ValueError):
                check_case("slugify", {"args": [text], "expected": "x"})

    def test_generated_literals_are_ascii_and_the_reference_passes_them(self):
        with tempfile.TemporaryDirectory() as tmp:
            rescore(REPLIES, Path(tmp))
            test_file = Path(tmp) / "tests" / "test_slugify.py"
            text = test_file.read_text(encoding="utf-8")
            self.assertTrue(text.isascii())
            self.assertIn("Caf\\xe9", text)
            ref = run_candidate("slugify", ROOT / "candidates" / "slugify" / "ref.py", test_file)
        self.assertEqual((ref["passed"], ref["failed"]), (8, 0), ref["failures"])

    def test_printable_rescore_counts_and_kills(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = rescore(REPLIES, Path(tmp))
        self.assertEqual(report["rule"], "printable")
        self.assertEqual(report["cases"]["slugify"], {"generated": 8, "accepted": 8, "rejected": 0})
        self.assertEqual(report["summary"]["reference_passed"], 3)
        self.assertEqual(report["summary"]["valid_kills"], 9)
        self.assertEqual(report["summary"]["survivors"], [])
        self.assertEqual(report["summary"]["false_failures"], [])


if __name__ == "__main__":
    unittest.main()
