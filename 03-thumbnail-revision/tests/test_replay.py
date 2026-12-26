"""Replay and scoring on the synthetic replies. Each planted problem is hit, a flag away from every change is dropped,
and a reply that is not valid is recorded and scores nothing."""

import tempfile
import unittest
from pathlib import Path

from thumb_check.cli import replay, score


class ReplayTests(unittest.TestCase):
    def test_each_planted_problem_is_flagged_with_the_right_type(self):
        with tempfile.TemporaryDirectory() as tmp:
            replay(Path(tmp))
            summary = score(Path(tmp))
        self.assertEqual(summary["planted_flagged_right_type"], 3)
        self.assertEqual(summary["planted_total"], 3)
        self.assertEqual(summary["planted_hit_pairs"], ["pair_03", "pair_04", "pair_05"])
        self.assertEqual(summary["control_kept_flags"], 0)
        self.assertEqual(summary["pairs_without_reply"], [])

    def test_a_flag_away_from_every_change_is_dropped(self):
        with tempfile.TemporaryDirectory() as tmp:
            records = {r["pair_id"]: r for r in replay(Path(tmp))}
        self.assertEqual(records["pair_02"]["kept"], [])
        self.assertEqual(records["pair_02"]["dropped"], 1)

    def test_a_broken_reply_is_recorded_and_scores_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            replies = tmp / "replies"
            replies.mkdir()
            (replies / "pair_03.json").write_text("Sure, here are the flags.", encoding="utf-8")
            records = {r["pair_id"]: r for r in replay(tmp / "out", replies)}
            summary = score(tmp / "out")
        self.assertIsNotNone(records["pair_03"]["parse_error"])
        self.assertEqual(records["pair_03"]["kept"], [])
        self.assertEqual(records["pair_04"]["parse_error"], "no saved reply")
        self.assertEqual(summary["planted_flagged_right_type"], 0)


if __name__ == "__main__":
    unittest.main()
