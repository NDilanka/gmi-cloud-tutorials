import json
import tempfile
import unittest
from pathlib import Path

from inbox_triage.triage import LABELS, ReplyRefused, check_reply, flags_for, load_board, load_key, user_prompt

ROOT = Path(__file__).resolve().parent.parent
GOOD = '{"label": "sponsor", "draft": "Thanks for the note. I will reply with my details soon."}'


class ReplyCheckTests(unittest.TestCase):
    def test_accepts_one_json_object(self):
        self.assertEqual(check_reply(GOOD), {"label": "sponsor", "draft": "Thanks for the note. I will reply with my details soon."})

    def assert_refused(self, text, code):
        with self.assertRaises(ReplyRefused) as ctx:
            check_reply(text)
        self.assertEqual(ctx.exception.code, code)

    def test_refuses_a_code_fence(self):
        self.assert_refused("```json\n" + GOOD + "\n```", "bad_output")

    def test_refuses_extra_keys(self):
        self.assert_refused('{"label": "fan", "draft": "Thanks!", "score": 1}', "bad_output")

    def test_refuses_a_label_outside_the_five(self):
        self.assert_refused('{"label": "press", "draft": "Thanks!"}', "bad_label")

    def test_refuses_an_empty_or_long_draft(self):
        self.assert_refused('{"label": "fan", "draft": "  "}', "bad_draft")
        self.assert_refused(json.dumps({"label": "fan", "draft": "x" * 601}), "bad_draft")


class FlagTests(unittest.TestCase):
    def test_flags_money_date_and_paid(self):
        self.assertEqual(flags_for("Our rate is set, paid on Friday."), ["money", "date", "paid"])

    def test_no_flags_for_a_plain_reply(self):
        self.assertEqual(flags_for("Thanks, I will read this and reply soon."), [])

    def test_numeric_date_is_flagged(self):
        self.assertEqual(flags_for("Let us talk on 12/28."), ["date"])


class BoardTests(unittest.TestCase):
    def test_the_board_has_ten_messages_and_a_full_key(self):
        messages = load_board(ROOT / "fixtures" / "board.json")
        key = load_key(ROOT / "fixtures" / "answer_key.json", [m["id"] for m in messages])
        self.assertEqual(len(messages), 10)
        self.assertEqual(sorted(set(key.values())), sorted(LABELS))
        for label in LABELS:
            self.assertEqual(sum(1 for v in key.values() if v == label), 2)

    def test_a_key_that_misses_a_message_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "key.json"
            path.write_text(json.dumps({"m01": "fan"}), encoding="utf-8")
            with self.assertRaises(ValueError):
                load_key(path, [f"m{i:02d}" for i in range(1, 11)])

    def test_the_prompt_carries_the_message_and_not_the_key(self):
        prompt = user_prompt({"id": "m01", "from": "Sender", "body": "Hello there."})
        self.assertIn("Hello there.", prompt)
        self.assertNotIn("m01", prompt)


if __name__ == "__main__":
    unittest.main()
