import ast
import unittest

from plant_check.tests_gen import build_test_file


class BuildTests(unittest.TestCase):
    def test_slugify_file_parses_and_imports_the_target(self):
        cases = [{"args": ["Hi!"], "expected": "hi"}, {"args": ["a b"], "expected": "a-b"}, {"args": ["!"], "expected": ""}, {"args": ["x"], "expected": "x"}]
        text = build_test_file("slugify", cases)
        ast.parse(text)
        self.assertIn("from target import slugify", text)
        self.assertIn("('Hi!', 'hi'),", text)
        self.assertIn("def test_slugify_returns(text, expected):", text)

    def test_roman_file_has_a_raises_block(self):
        cases = [{"args": [1], "expected": "I"}, {"args": [4], "expected": "IV"},
                 {"args": [0], "expected": {"raises": "ValueError"}}, {"args": [4000], "expected": {"raises": "ValueError"}}]
        text = build_test_file("roman_numerals", cases)
        ast.parse(text)
        self.assertIn("def test_roman_numerals_raises(number):", text)
        self.assertIn("    0,\n", text)

    def test_quotes_in_a_value_stay_inside_one_literal(self):
        text = build_test_file("slugify", [{"args": ["it's"], "expected": "it-s"}] * 4)
        module = ast.parse(text)
        rows = [node for node in ast.walk(module) if isinstance(node, ast.Constant) and node.value == "it's"]
        self.assertTrue(rows)
