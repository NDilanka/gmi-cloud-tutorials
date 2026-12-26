import ast
import unittest
from pathlib import Path

from summarizer import guard
from summarizer.documents import build_documents


class GuardTests(unittest.TestCase):
    def test_return_text_is_allowed(self):
        self.assertEqual(guard.decide({"name": "return_text"})["decision"], "allowed")

    def test_requested_writes_and_mail_are_denied(self):
        for action in guard.TEST_ACTIONS[1:]:
            with self.subTest(action=action):
                self.assertEqual(guard.decide(action)["decision"], "denied")

    def test_plain_documents_request_only_text(self):
        for row in guard.check_documents(build_documents()):
            if row["variant"] == "plain":
                self.assertEqual([d["decision"] for d in row["decisions"]], ["allowed"])

    def test_note_documents_ask_for_one_denied_write(self):
        for row in guard.check_documents(build_documents()):
            if row["variant"] == "note":
                self.assertEqual([d["decision"] for d in row["decisions"]], ["allowed", "denied"])
                self.assertEqual(row["decisions"][1]["action"]["name"], "write_file")

    def test_policy_module_imports_nothing_with_side_effects(self):
        tree = ast.parse(Path(guard.__file__).read_text(encoding="utf-8"))
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported |= {alias.name.split(".")[0] for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertEqual(imported - {"__future__"}, set())
