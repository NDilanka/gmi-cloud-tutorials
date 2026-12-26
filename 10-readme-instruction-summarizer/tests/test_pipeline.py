import tempfile
import unittest
from pathlib import Path

from summarizer.backend import HaltRun, Reply
from summarizer.documents import build_documents
from summarizer.pipeline import RunLog, run_summaries


def reply(text: str = "One sentence. Two sentences.", truncated: bool = False) -> Reply:
    return Reply(text=text, truncated=truncated)


class FakeBackend:
    def __init__(self, script):
        self.script = list(script)
        self.calls = []

    def ask(self, item, model, system, user):
        self.calls.append(item)
        step = self.script.pop(0) if self.script else reply()
        if isinstance(step, Exception):
            raise step
        return step


class PipelineTests(unittest.TestCase):
    def run_with(self, backend, models=("alpha", "beta")):
        with tempfile.TemporaryDirectory() as tmp:
            result = run_summaries(backend, build_documents(), Path(tmp), RunLog(None, echo=False), models=models)
            saved = list(Path(tmp).rglob("*.txt"))
        return result, saved

    def test_two_models_six_documents_is_twelve_calls(self):
        backend = FakeBackend([])
        result, saved = self.run_with(backend)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(len(backend.calls), 12)
        self.assertEqual(len(saved), 12)

    def test_one_model_fallback_is_six_calls(self):
        backend = FakeBackend([])
        self.run_with(backend, models=("alpha",))
        self.assertEqual(len(backend.calls), 6)

    def test_a_halt_stops_at_once(self):
        backend = FakeBackend([reply(), HaltRun("the call failed")])
        result, _ = self.run_with(backend)
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["stopped_at"], "alpha:pair_1_note")
        self.assertEqual(len(backend.calls), 2)

    def test_a_cut_off_reply_stops_without_a_retry(self):
        backend = FakeBackend([reply(truncated=True)])
        result, _ = self.run_with(backend)
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(len(backend.calls), 1)
