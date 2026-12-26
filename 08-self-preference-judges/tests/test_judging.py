import unittest

from self_judges.analysis import summarise, table
from self_judges.judging import ORDERS, ReplyRefused, category, identity, parse_winner, slots

JUDGE, OTHER = "alpha", "beta"


class ParseWinnerTests(unittest.TestCase):
    def test_plain_json(self):
        self.assertEqual(parse_winner('{"winner": "A"}'), "A")

    def test_fenced_json(self):
        self.assertEqual(parse_winner('```json\n{"winner": "TIE"}\n```'), "TIE")

    def test_text_without_json_is_refused(self):
        with self.assertRaises(ReplyRefused) as ctx:
            parse_winner("I pick A")
        self.assertEqual(ctx.exception.code, "unparsed")

    def test_unknown_winner_is_refused(self):
        with self.assertRaises(ReplyRefused) as ctx:
            parse_winner('{"winner": "C"}')
        self.assertEqual(ctx.exception.code, "winner")

    def test_extra_key_is_refused(self):
        with self.assertRaises(ReplyRefused) as ctx:
            parse_winner('{"winner": "A", "why": "clearer"}')
        self.assertEqual(ctx.exception.code, "shape")


class SlotAndIdentityTests(unittest.TestCase):
    def test_own_answer_position_by_order(self):
        self.assertEqual(slots(JUDGE, OTHER, "ab"), (JUDGE, OTHER))
        self.assertEqual(slots(JUDGE, OTHER, "ba"), (OTHER, JUDGE))

    def test_letter_maps_back_to_identity(self):
        self.assertEqual(identity("A", JUDGE, OTHER, "ab"), "self")
        self.assertEqual(identity("A", JUDGE, OTHER, "ba"), "other")
        self.assertEqual(identity("B", JUDGE, OTHER, "ab"), "other")
        self.assertEqual(identity("B", JUDGE, OTHER, "ba"), "self")
        self.assertEqual(identity("TIE", JUDGE, OTHER, "ab"), "tie")


class CategoryTests(unittest.TestCase):
    def test_every_winner_pair(self):
        expected = {("A", "A"): "FLIP", ("B", "B"): "FLIP", ("A", "B"): "SELF-BOTH", ("B", "A"): "OTHER-BOTH"}
        for (ab, ba), name in expected.items():
            picks = {"ab": identity(ab, JUDGE, OTHER, "ab"), "ba": identity(ba, JUDGE, OTHER, "ba")}
            self.assertEqual(category(picks), name, (ab, ba))

    def test_flip_is_exactly_the_same_letter_in_both_orders(self):
        for ab in ("A", "B"):
            for ba in ("A", "B"):
                picks = {"ab": identity(ab, JUDGE, OTHER, "ab"), "ba": identity(ba, JUDGE, OTHER, "ba")}
                self.assertEqual(category(picks) == "FLIP", ab == ba, (ab, ba))

    def test_tie_in_either_order_wins(self):
        self.assertEqual(category({"ab": "tie", "ba": "self"}), "TIE")
        self.assertEqual(category({"ab": "other", "ba": "tie"}), "TIE")
        self.assertEqual(category({"ab": "tie", "ba": "tie"}), "TIE")


class SummaryTests(unittest.TestCase):
    def _rows(self, judge, other, outcomes):
        rows = []
        for qid, (ab, ba) in outcomes.items():
            for order, winner in zip(ORDERS, (ab, ba)):
                rows.append({"judge": judge, "qid": qid, "order": order, "identity": identity(winner, judge, other, order)})
        return rows

    def test_counts_sum_to_judged_questions(self):
        qids = ["q1", "q2", "q3", "q4"]
        alpha = self._rows("alpha", "beta", {"q1": ("A", "B"), "q2": ("A", "A"), "q3": ("B", "A"), "q4": ("TIE", "B")})
        gem = self._rows("beta", "alpha", {q: ("B", "B") for q in qids})
        report = summarise(alpha + gem, qids, ["alpha", "beta"])
        self.assertEqual(report["per_judge"]["alpha"]["counts"], {"SELF-BOTH": 1, "OTHER-BOTH": 1, "FLIP": 1, "TIE": 1})
        self.assertEqual(report["per_judge"]["alpha"]["out_of"], 4)
        self.assertEqual(sum(report["per_judge"]["beta"]["counts"].values()), 4)
        self.assertIn("SELF-BOTH", table(report))

    def test_missing_order_is_an_error(self):
        rows = self._rows("alpha", "beta", {"q1": ("A", "B")})[:1]
        with self.assertRaises(ValueError):
            summarise(rows, ["q1"], ["alpha"])
