import json
import unittest
from pathlib import Path

from wb_mermaid import mermaid
from wb_mermaid.compare import norm, score

ROOT = Path(__file__).resolve().parent.parent
TRUTH = json.loads((ROOT / "fixtures" / "truth.json").read_text(encoding="utf-8"))


def diagram_from_truth(sketch: dict) -> mermaid.Diagram:
    d = mermaid.Diagram(direction="TD")
    for node in sketch["nodes"]:
        d.nodes[node["id"]] = node["label"]
    for edge in sketch["edges"]:
        d.edges.append(mermaid.Edge(edge["from"], edge["to"], edge["label"]))
    return d


class ScoreTests(unittest.TestCase):
    def test_the_answer_key_scores_perfectly_against_itself(self):
        for sketch in TRUTH["sketches"]:
            result = score(sketch, diagram_from_truth(sketch))
            self.assertEqual(result["nodes"]["precision"], 1.0)
            self.assertEqual(result["nodes"]["recall"], 1.0)
            self.assertEqual(result["edges"]["precision"], 1.0)
            self.assertEqual(result["edges"]["recall"], 1.0)
            self.assertEqual(result["edges"]["label_right"], result["edges"]["label_checked"])
            self.assertEqual(result["edges"]["reversed"], [])

    def test_a_reversed_arrow_is_counted_once_as_reversed(self):
        sketch = TRUTH["sketches"][0]
        d = diagram_from_truth(sketch)
        first = d.edges[0]
        d.edges[0] = mermaid.Edge(first.target, first.source, first.label)
        result = score(sketch, d)
        self.assertEqual(len(result["edges"]["reversed"]), 1)
        self.assertEqual(result["edges"]["missing"], [])
        self.assertEqual(result["edges"]["extra"], [])
        self.assertLess(result["edges"]["precision"], 1.0)

    def test_a_missing_box_lowers_node_recall_and_its_arrows_show_as_missing(self):
        sketch = TRUTH["sketches"][0]
        d = diagram_from_truth(sketch)
        d.nodes.pop("N6")
        d.edges = [e for e in d.edges if "N6" not in (e.source, e.target)]
        result = score(sketch, d)
        self.assertEqual(result["nodes"]["missing"], ["Ready for pickup"])
        self.assertEqual(result["nodes"]["precision"], 1.0)
        self.assertEqual(result["nodes"]["recall"], round(5 / 6, 3))
        self.assertEqual(result["edges"]["missing"], ["Test heating -> Ready for pickup"])

    def test_an_extra_box_lowers_node_precision(self):
        sketch = TRUTH["sketches"][0]
        d = diagram_from_truth(sketch)
        d.nodes["N7"] = "Coffee break"
        result = score(sketch, d)
        self.assertEqual(result["nodes"]["extra"], ["coffee break"])
        self.assertEqual(result["nodes"]["precision"], round(6 / 7, 3))

    def test_wrong_arrow_text_is_reported_apart_from_direction(self):
        sketch = TRUTH["sketches"][0]
        d = diagram_from_truth(sketch)
        index = [i for i, e in enumerate(d.edges) if e.label == "yes"][0]
        old = d.edges[index]
        d.edges[index] = mermaid.Edge(old.source, old.target, "maybe")
        result = score(sketch, d)
        self.assertEqual(result["edges"]["label_right"], result["edges"]["label_checked"] - 1)
        self.assertEqual(result["edges"]["label_wrong"][0]["found_label"], "maybe")
        self.assertEqual(result["edges"]["recall"], 1.0)

    def test_text_is_compared_ignoring_case_and_punctuation(self):
        self.assertEqual(norm("Cord frayed?"), norm("cord  FRAYED"))
        self.assertIsNone(norm(None))


if __name__ == "__main__":
    unittest.main()
