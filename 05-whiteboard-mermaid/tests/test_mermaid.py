import unittest

from wb_mermaid import mermaid

VALID = """flowchart TD
  N1["Drop-off"]
  N2["Check the cord"]
  N3["Cord frayed?"]
  N1 --> N2
  N2 --> N3
  N3 -- "yes" --> N2
"""


class ValidDiagramTests(unittest.TestCase):
    def test_boxes_and_arrows_are_parsed(self):
        d = mermaid.check(VALID)
        self.assertEqual(d.direction, "TD")
        self.assertEqual(list(d.nodes.values()), ["Drop-off", "Check the cord", "Cord frayed?"])
        self.assertEqual(len(d.edges), 3)
        self.assertEqual(d.edges[2].label, "yes")
        self.assertIsNone(d.edges[0].label)

    def test_one_code_fence_is_removed(self):
        self.assertEqual(len(mermaid.check("```mermaid\n" + VALID + "```\n").nodes), 3)

    def test_left_to_right_is_allowed(self):
        self.assertEqual(mermaid.check(VALID.replace("TD", "LR")).direction, "LR")

    def test_render_then_check_gives_the_same_diagram(self):
        d = mermaid.check(VALID)
        self.assertEqual(mermaid.check(mermaid.render(d)), d)


class RefusalTests(unittest.TestCase):
    def assert_refused(self, text, codes):
        with self.assertRaises(mermaid.MermaidError) as ctx:
            mermaid.check(text)
        self.assertIn(ctx.exception.code, codes)

    def test_prose_before_the_header(self):
        self.assert_refused("Here is the diagram:\n" + VALID, {"bad_header"})

    def test_click_binding_is_refused(self):
        self.assert_refused(VALID + 'click N1 "https://example.com/x"\n', {"forbidden_content"})

    def test_style_and_class_statements_are_refused(self):
        self.assert_refused(VALID + "style N1 fill:#f00\n", {"forbidden_content"})
        self.assert_refused(VALID + "classDef hot fill:#f00\n", {"forbidden_content"})

    def test_subgraph_is_refused(self):
        self.assert_refused(VALID + "subgraph S\n", {"forbidden_content"})

    def test_directive_line_is_refused(self):
        text = VALID.replace("flowchart TD\n", "flowchart TD\n%%{init: {'theme': 'dark'}}%%\n", 1)
        self.assert_refused(text, {"forbidden_content"})

    def test_html_links_and_symbols_in_box_text_are_refused(self):
        self.assert_refused(VALID.replace("Drop-off", "<img src=x onerror=alert(1)>"), {"bad_text", "bad_syntax"})
        self.assert_refused(VALID.replace("Drop-off", "see http://example.com"), {"bad_text"})
        self.assert_refused(VALID.replace("Drop-off", "a$b"), {"bad_text"})

    def test_quotes_inside_box_text_are_refused(self):
        self.assert_refused(VALID.replace("Drop-off", 'say "hi"'), {"bad_syntax"})

    def test_arrow_to_an_undefined_box(self):
        self.assert_refused(VALID + "N1 --> N9\n", {"undefined_node"})

    def test_duplicate_box_and_arrow(self):
        self.assert_refused(VALID + 'N1["Again"]\n', {"duplicate_node"})
        self.assert_refused(VALID + "N1 --> N2\n", {"duplicate_edge"})

    def test_self_loop(self):
        self.assert_refused(VALID + "N1 --> N1\n", {"self_loop"})

    def test_too_many_boxes(self):
        lines = ["flowchart TD"] + [f'  N{i}["Box {i}"]' for i in range(1, 27)]
        self.assert_refused("\n".join(lines), {"too_many"})

    def test_too_long(self):
        self.assert_refused("flowchart TD\n" + "\n".join(["  N1 --> N2"] * 81), {"too_long"})

    def test_empty_and_box_free_replies(self):
        self.assert_refused("", {"empty"})
        self.assert_refused("flowchart TD", {"no_nodes"})

    def test_blank_line_inside_the_diagram(self):
        self.assert_refused(VALID.replace("N1 --> N2", "\nN1 --> N2"), {"bad_syntax"})

    def test_ids_must_be_n_followed_by_digits(self):
        self.assert_refused(VALID.replace("N1", "A1"), {"bad_syntax", "undefined_node"})


if __name__ == "__main__":
    unittest.main()
