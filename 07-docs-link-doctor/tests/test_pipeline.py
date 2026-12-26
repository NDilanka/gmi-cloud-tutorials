import tempfile
import unittest
from pathlib import Path

from docs_doctor.backend import HaltRun, Reply
from docs_doctor.checker import Broken
from docs_doctor.pipeline import RunLog, run_links

LINKS = [
    Broken("a.md", "x", "b.md", "[x](b.md)", "b.md", (("c.md", "C"),)),
    Broken("d.md", "y", "e.md", "[y](e.md)", "e.md", ()),
]


class ScriptedBackend:
    def __init__(self, replies=(), error=None):
        self.replies = list(replies)
        self.error = error
        self.calls = []

    def ask(self, item, system, user):
        self.calls.append(item)
        if self.error:
            raise HaltRun(self.error)
        return Reply(self.replies.pop(0), False)


class PipelineTests(unittest.TestCase):
    def run_with(self, backend):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        return run_links(LINKS, backend, Path(tmp.name), RunLog(None, echo=False))

    def test_accepted_picks_and_an_abstention_both_run(self):
        outcomes = self.run_with(ScriptedBackend(['{"pick": "c.md", "reason": "Same topic."}', '{"pick": "none", "reason": "Page is gone."}']))
        self.assertEqual([o.status for o in outcomes], ["accepted", "accepted"])
        self.assertEqual([o.pick for o in outcomes], ["c.md", "none"])

    def test_a_refused_pick_stops_the_run_and_nothing_is_retried(self):
        backend = ScriptedBackend(['{"pick": "zzz.md", "reason": "not listed"}'])
        outcomes = self.run_with(backend)
        self.assertEqual([o.status for o in outcomes], ["rejected", "not_run"])
        self.assertEqual(backend.calls, ["a.md::b.md"])

    def test_a_backend_error_stops_the_run_and_nothing_is_retried(self):
        backend = ScriptedBackend(error="the saved reply could not be read")
        outcomes = self.run_with(backend)
        self.assertEqual([o.status for o in outcomes], ["error", "not_run"])
        self.assertEqual(len(backend.calls), 1)


if __name__ == "__main__":
    unittest.main()
