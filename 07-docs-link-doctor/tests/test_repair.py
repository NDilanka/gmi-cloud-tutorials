import unittest

from docs_doctor.checker import Broken
from docs_doctor.repair import NONE, ReplyRefused, build_changes, check_reply, rewrite_link, user_prompt

CANDS = (("config.md", "Configuration"), ("api/webhook-events.md", "Webhook events"))


class ReplyCheckTests(unittest.TestCase):
    def test_accepts_a_candidate_and_none(self):
        self.assertEqual(check_reply('{"pick": "config.md", "reason": "Same topic."}', CANDS)["pick"], "config.md")
        self.assertEqual(check_reply('{"pick": "none", "reason": "No match."}', CANDS)["pick"], NONE)

    def test_refuses_a_pick_outside_the_list(self):
        with self.assertRaises(ReplyRefused) as ctx:
            check_reply('{"pick": "guides/other.md", "reason": "x"}', CANDS)
        self.assertEqual(ctx.exception.code, "bad_pick")

    def test_refuses_extra_keys_fences_and_empty_or_long_reasons(self):
        bad = [
            '{"pick": "none", "reason": "x", "extra": 1}',
            '```json\n{"pick": "none", "reason": "x"}\n```',
            '{"pick": "none", "reason": ""}',
            '{"pick": "none", "reason": "' + "x" * 201 + '"}',
        ]
        for text in bad:
            with self.assertRaises(ReplyRefused):
                check_reply(text, CANDS)


class RewriteTests(unittest.TestCase):
    def test_a_fix_stays_relative_to_its_file(self):
        out = rewrite_link("1. Read the [configuration guide](../confg.md) now.", "guides/quickstart.md", "../confg.md", "config.md")
        self.assertIn("](../config.md)", out)

    def test_a_fragment_is_kept(self):
        out = rewrite_link("[a](auth.md#keys)", "api/reference.md", "auth.md#keys", "api/authentication.md")
        self.assertEqual(out, "[a](authentication.md#keys)")

    def test_an_abstention_changes_nothing(self):
        texts = {"config.md": "[w](api/webhooks.md)\n"}
        picks = [{"source": "config.md", "target": "api/webhooks.md", "pick": NONE}]
        self.assertEqual(build_changes(texts, picks), {})


class PromptTests(unittest.TestCase):
    def test_the_prompt_lists_the_candidates_and_never_names_the_key(self):
        b = Broken("config.md", "webhooks", "api/webhooks.md", "Webhook targets are [webhooks](api/webhooks.md).", "api/webhooks.md", CANDS)
        prompt = user_prompt(b)
        self.assertIn("- api/webhook-events.md: Webhook events", prompt)
        self.assertNotIn("answer_key", prompt)


if __name__ == "__main__":
    unittest.main()
