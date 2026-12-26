import json
import unittest

from plant_check.cases import ReplyRefused, check_case, parse_reply, validate_cases


class ParseReplyTests(unittest.TestCase):
    def test_plain_object(self):
        text = json.dumps({"cases": [{"args": ["a"], "expected": "a"}] * 4})
        self.assertEqual(len(parse_reply(text)), 4)

    def test_fenced_object(self):
        text = "```json\n" + json.dumps({"cases": [{"args": ["x"], "expected": "x"}] * 4}) + "\n```"
        self.assertEqual(len(parse_reply(text)), 4)

    def test_prose_is_refused(self):
        with self.assertRaises(ReplyRefused) as ctx:
            parse_reply("Here are the tests.")
        self.assertEqual(ctx.exception.code, "unparsed")

    def test_extra_key_is_refused(self):
        text = json.dumps({"cases": [{"args": ["x"], "expected": "x"}] * 4, "code": "def f(): pass"})
        with self.assertRaises(ReplyRefused) as ctx:
            parse_reply(text)
        self.assertEqual(ctx.exception.code, "shape")

    def test_too_few_cases_is_refused(self):
        with self.assertRaises(ReplyRefused) as ctx:
            parse_reply(json.dumps({"cases": [{"args": ["x"], "expected": "x"}]}))
        self.assertEqual(ctx.exception.code, "count")


class CaseTests(unittest.TestCase):
    def test_roman_raises_is_accepted(self):
        case = {"args": [0], "expected": {"raises": "ValueError"}}
        self.assertEqual(check_case("roman_numerals", case), case)

    def test_bool_is_not_an_integer(self):
        with self.assertRaises(ValueError):
            check_case("roman_numerals", {"args": [True], "expected": "I"})

    def test_non_ascii_text_is_refused_by_the_original_rule(self):
        with self.assertRaises(ValueError):
            check_case("slugify", {"args": ["café"], "expected": "cafe"}, rule="ascii")

    def test_printable_non_ascii_text_is_accepted(self):
        case = {"args": ["café"], "expected": "caf"}
        self.assertEqual(check_case("slugify", case), case)

    def test_interval_with_start_after_end_is_rejected(self):
        with self.assertRaises(ValueError):
            check_case("merge_intervals", {"args": [[[5, 1]]], "expected": []})

    def test_raises_is_not_allowed_for_slugify(self):
        with self.assertRaises(ValueError):
            check_case("slugify", {"args": ["a"], "expected": {"raises": "ValueError"}})

    def test_extra_keys_in_a_case_are_rejected(self):
        with self.assertRaises(ValueError):
            check_case("slugify", {"args": ["a"], "expected": "a", "note": "x"})

    def test_validate_splits_accepted_and_rejected(self):
        accepted, rejected = validate_cases("slugify", [{"args": ["ok"], "expected": "ok"}, {"args": [1], "expected": "x"}])
        self.assertEqual(len(accepted), 1)
        self.assertEqual(rejected[0]["index"], 2)
