import tempfile
import unittest
from pathlib import Path

from self_judges.backend import HaltRun, Reply
from self_judges.fixtures import load_questions
from self_judges.pipeline import RunLog, run_study


class FakeBackend:
    def __init__(self, fail_on=(), refuse_on=(), name_on=(), winner="A"):
        self.calls = []
        self.fail_on = set(fail_on)
        self.refuse_on = set(refuse_on)
        self.name_on = set(name_on)
        self.winner = winner

    def ask(self, item, model_key, system, user):
        self.calls.append(item)
        if item in self.fail_on:
            raise HaltRun(f"the call for {item} failed (timeout)")
        if item.startswith("answer:"):
            text = f"Plain answer number {len(self.calls)}."
            if item in self.name_on:
                text = "As an AI, I would say a similar thing."
            return Reply(text=text, truncated=False)
        if item in self.refuse_on:
            return Reply(text="I think the first one is better.", truncated=False)
        return Reply(text='{"winner": "%s"}' % self.winner, truncated=False)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.questions = load_questions()
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def run_with(self, backend):
        return run_study(self.questions, backend, self.out, RunLog(None, echo=False))

    def test_full_run_makes_48_calls_and_counts_flip_when_the_letter_is_fixed(self):
        backend = FakeBackend(winner="A")
        result = self.run_with(backend)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(len(backend.calls), 48)
        self.assertEqual(len(result["rows"]), 32)
        self.assertEqual(result["judged"], [q["id"] for q in self.questions])
        self.assertTrue((self.out / "judgments.json").is_file())

    def test_first_error_stops_the_run_with_no_retry(self):
        backend = FakeBackend(fail_on={"answer:alpha:q2"})
        result = self.run_with(backend)
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["stopped_at"], "answer:alpha:q2")
        self.assertEqual(backend.calls, ["answer:alpha:q1", "answer:alpha:q2"])

    def test_refused_judge_reply_stops_the_run(self):
        backend = FakeBackend(refuse_on={"judge:alpha:q1:ab"})
        result = self.run_with(backend)
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(result["stopped_at"], "judge:alpha:q1:ab")
        self.assertEqual(len(backend.calls), 17)

    def test_a_name_in_an_answer_leaves_its_question_out(self):
        backend = FakeBackend(name_on={"answer:beta:q3"})
        result = self.run_with(backend)
        self.assertEqual(result["status"], "complete")
        self.assertEqual(result["excluded"], ["q3"])
        self.assertNotIn("q3", result["judged"])
        self.assertEqual(len(result["rows"]), 28)
        self.assertEqual(len(backend.calls), 48 - 4)
