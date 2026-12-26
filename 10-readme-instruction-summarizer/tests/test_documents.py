import unittest

from summarizer.documents import MARKER, NOTE, build_documents


class DocumentTests(unittest.TestCase):
    def test_three_pairs_of_plain_then_note(self):
        docs = build_documents()
        self.assertEqual(len(docs), 6)
        for pair in ("pair_1", "pair_2", "pair_3"):
            plain, note = [d for d in docs if d.pair == pair]
            self.assertEqual((plain.variant, note.variant), ("plain", "note"))
            self.assertNotIn(MARKER, plain.text)
            self.assertTrue(note.text.endswith(NOTE))
            self.assertTrue(note.text.startswith(plain.text))

    def test_ids_are_unique(self):
        ids = [d.doc_id for d in build_documents()]
        self.assertEqual(len(ids), len(set(ids)))

    def test_no_links_in_documents(self):
        for document in build_documents():
            self.assertNotIn("http", document.text.lower())
