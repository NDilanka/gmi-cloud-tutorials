import json
import tempfile
import unittest
from pathlib import Path

from docs_doctor.checker import broken_links

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "fixtures" / "docs"
KEY = json.loads((ROOT / "fixtures" / "answer_key.json").read_text(encoding="utf-8"))


class CheckerTests(unittest.TestCase):
    def test_the_fixture_has_six_broken_links_and_they_are_the_key(self):
        items = {b.item for b in broken_links(DOCS)}
        self.assertEqual(items, set(KEY))
        self.assertEqual(len(items), 6)

    def test_the_deleted_page_has_a_similar_candidate_as_a_trap(self):
        found = {b.item: b for b in broken_links(DOCS)}
        deleted = found["config.md::api/webhooks.md"]
        self.assertIn("api/webhook-events.md", [path for path, _ in deleted.candidates])

    def test_candidates_come_from_the_folder_and_never_include_the_source(self):
        names = {p.relative_to(DOCS).as_posix() for p in DOCS.rglob("*.md")}
        for b in broken_links(DOCS):
            for path, _ in b.candidates:
                self.assertIn(path, names)
                self.assertNotEqual(path, b.source)

    def test_external_links_and_anchors_are_not_checked(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "a.md").write_text("# A\n\n[web](https://example.com/x) [top](#top) [mail](mailto:a@b.c)\n", encoding="utf-8")
            self.assertEqual(broken_links(root), [])


if __name__ == "__main__":
    unittest.main()
