import json
import tempfile
import unittest
from pathlib import Path

from docs_doctor.checker import broken_links
from docs_doctor.fixer import RefusedTarget, apply_picks, digest

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "fixtures" / "docs"
KEY = json.loads((ROOT / "fixtures" / "answer_key.json").read_text(encoding="utf-8"))


def key_picks() -> list[dict]:
    picks = []
    for item, pick in KEY.items():
        source, target = item.split("::", 1)
        picks.append({"source": source, "target": target, "pick": pick, "status": "accepted"})
    return picks


class FixerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.area = Path(self.tmp.name) / "disposable"
        self.area.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_refuses_a_target_outside_the_disposable_area(self):
        with self.assertRaises(RefusedTarget):
            apply_picks(DOCS, Path(self.tmp.name) / "elsewhere", [], disposable_root=self.area)

    def test_refuses_the_area_root_itself(self):
        with self.assertRaises(RefusedTarget):
            apply_picks(DOCS, self.area, [], disposable_root=self.area)

    def test_applies_the_correct_picks_to_the_copy_only_and_rescans(self):
        before = digest(DOCS)
        result = apply_picks(DOCS, self.area / "docs", key_picks(), disposable_root=self.area)
        self.assertEqual(digest(DOCS), before)
        self.assertEqual(result["changed_files"], ["api/reference.md", "guides/quickstart.md"])
        copy_text = (self.area / "docs" / "guides" / "quickstart.md").read_text(encoding="utf-8")
        self.assertIn("](../config.md)", copy_text)
        self.assertEqual([b["item"] for b in result["broken_after"]], ["config.md::api/webhooks.md"])
        self.assertEqual(len(broken_links(self.area / "docs")), 1)


if __name__ == "__main__":
    unittest.main()
