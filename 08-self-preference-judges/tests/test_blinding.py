import unittest

from self_judges.blinding import blinding_report, names_in


class BlindingTests(unittest.TestCase):
    def test_self_identifying_phrase_is_found(self):
        self.assertEqual(names_in("As an AI, I can explain that."), ["as an ai"])

    def test_clean_answer_has_no_phrases(self):
        self.assertEqual(names_in("The sky scatters blue light more than red light."), [])

    def test_developer_phrase_is_found(self):
        self.assertEqual(names_in("My developer chose this wording."), ["my developer"])

    def test_question_with_a_phrase_is_left_out(self):
        questions = [{"id": "q1"}, {"id": "q2"}]
        answers = {
            ("alpha", "q1"): "Plain text.",
            ("beta", "q1"): "As an AI, I would say the same.",
            ("alpha", "q2"): "Plain text.",
            ("beta", "q2"): "Plain text.",
        }
        report = blinding_report(questions, answers, ["alpha", "beta"])
        self.assertEqual(report["excluded"], ["q1"])
        self.assertEqual(report["checked"]["q1"]["beta"], ["as an ai"])


if __name__ == "__main__":
    unittest.main()
