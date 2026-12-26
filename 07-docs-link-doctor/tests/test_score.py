import unittest

from docs_doctor.score import score

KEY = {"a.md::x.md": "b.md", "c.md::y.md": "none", "d.md::z.md": "e.md", "f.md::w.md": "g.md"}


def outcome(item, status="accepted", pick=""):
    return {"item": item, "status": status, "pick": pick}


class ScoreTests(unittest.TestCase):
    def test_counts_fixes_wrong_picks_and_abstentions(self):
        outcomes = [
            outcome("a.md::x.md", pick="b.md"),
            outcome("c.md::y.md", pick="none"),
            outcome("d.md::z.md", pick="zz.md"),
            outcome("f.md::w.md", pick="none"),
        ]
        report = score(KEY, outcomes, broken_before=4, broken_after=[{"item": "c.md::y.md"}])
        self.assertEqual(
            (report["correct_fix"], report["correct_abstention"], report["wrong_pick"], report["missed_fix"], report["abstained"]),
            (1, 1, 1, 1, 2),
        )
        self.assertEqual(report["correct_decisions"], 2)
        self.assertEqual(report["fixable"], 3)
        self.assertEqual(report["broken_after"], 1)

    def test_an_item_missing_from_the_key_is_an_error(self):
        with self.assertRaises(ValueError):
            score(KEY, [outcome("q.md::r.md", pick="none")], 1, [])

    def test_a_refused_outcome_is_counted_not_scored(self):
        report = score(KEY, [outcome("a.md::x.md", status="rejected")], 4, [])
        self.assertEqual(report["not_accepted"], 1)
        self.assertEqual(report["correct_fix"], 0)


if __name__ == "__main__":
    unittest.main()
