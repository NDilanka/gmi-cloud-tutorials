import json
import tempfile
import unittest
from pathlib import Path

from plant_check.backend import HaltRun, Reply
from plant_check.cli import GOLDEN
from plant_check.pipeline import RunLog, run_generation

NAMES = ("slugify", "merge_intervals", "roman_numerals")


class FakeBackend:
    model = "fake"

    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def ask(self, item, system, user):
        self.calls.append(item)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return Reply(text=reply, truncated=False)


def golden_reply(name):
    return json.dumps({"cases": json.loads(GOLDEN.read_text(encoding="utf-8"))[name]})


class PipelineTests(unittest.TestCase):
    def run_with(self, replies):
        backend = FakeBackend(replies)
        with tempfile.TemporaryDirectory() as tmp:
            result = run_generation(backend, Path(tmp), RunLog(None, echo=False))
        return result, backend

    def test_complete_run_accepts_all_three(self):
        result, backend = self.run_with([golden_reply(n) for n in NAMES])
        self.assertEqual(result["status"], "complete")
        self.assertEqual(len(backend.calls), 3)
        self.assertEqual(set(result["accepted"]), set(NAMES))

    def test_backend_error_stops_at_once(self):
        result, backend = self.run_with([golden_reply("slugify"), HaltRun("the call for cases:merge_intervals failed (timeout)"), golden_reply("roman_numerals")])
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["stopped_at"], "cases:merge_intervals")
        self.assertEqual(len(backend.calls), 2)

    def test_refused_reply_stops_without_a_retry(self):
        result, backend = self.run_with(["Sure, here are the tests: def test_x(): pass", golden_reply("slugify")])
        self.assertEqual(result["stopped_at"], "cases:slugify")
        self.assertEqual(len(backend.calls), 1)

    def test_too_few_usable_cases_stops(self):
        bad = json.dumps({"cases": [{"args": [1], "expected": "x"}] * 5})
        result, _ = self.run_with([bad])
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["stopped_at"], "cases:slugify")
