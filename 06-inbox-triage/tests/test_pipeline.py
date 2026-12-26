import tempfile
import unittest
from pathlib import Path

from inbox_triage.backend import HaltRun, Reply
from inbox_triage.pipeline import RunLog, run_messages

MESSAGES = [{"id": f"m{i:02d}", "from": "Sender", "body": f"Message {i}."} for i in range(1, 4)]
GOOD = '{"label": "fan", "draft": "Thanks, glad it helped."}'


class FakeBackend:
    def __init__(self, replies):
        self.replies = replies
        self.calls = []

    def triage(self, message):
        self.calls.append(message["id"])
        item = self.replies[message["id"]]
        if isinstance(item, BaseException):
            raise item
        return Reply(text=item, truncated=False)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name) / "out"

    def tearDown(self):
        self.tmp.cleanup()

    def run_with(self, replies):
        backend = FakeBackend(replies)
        return backend, run_messages(MESSAGES, backend, self.out, RunLog(None, echo=False))

    def test_all_accepted(self):
        backend, outcomes = self.run_with({"m01": GOOD, "m02": GOOD, "m03": GOOD})
        self.assertEqual([o.status for o in outcomes], ["accepted"] * 3)
        self.assertEqual(outcomes[0].label, "fan")
        self.assertEqual(outcomes[0].flags, ())

    def test_a_refused_reply_stops_the_run(self):
        backend, outcomes = self.run_with({"m01": GOOD, "m02": "Sure, here is my answer", "m03": GOOD})
        self.assertEqual([o.status for o in outcomes], ["accepted", "rejected", "not_run"])
        self.assertEqual(outcomes[1].code, "bad_output")
        self.assertEqual(backend.calls, ["m01", "m02"])
        self.assertTrue((self.out / "replies" / "m02.txt").is_file())

    def test_a_backend_error_stops_with_no_retry(self):
        backend, outcomes = self.run_with({"m01": HaltRun("the saved reply could not be read"), "m02": GOOD, "m03": GOOD})
        self.assertEqual([o.status for o in outcomes], ["error", "not_run", "not_run"])
        self.assertEqual(backend.calls, ["m01"])

    def test_flags_are_recorded_on_the_outcome(self):
        _, outcomes = self.run_with({"m01": '{"label": "sponsor", "draft": "The fee is set, paid monthly."}', "m02": GOOD, "m03": GOOD})
        self.assertEqual(outcomes[0].flags, ("money", "paid"))


if __name__ == "__main__":
    unittest.main()
