import unittest

from thumb_check.score import kept_flags, parse_flags, score_run


class ScoreTests(unittest.TestCase):
    def test_plain_and_fenced_json_both_parse(self):
        self.assertEqual(parse_flags('{"flags": []}'), [])
        self.assertEqual(parse_flags('```json\n{"flags": [{"type": "other", "box": [0, 0, 1, 1], "reason": "x"}]}\n```')[0]["type"], "other")

    def test_non_json_and_wrong_shape_raise(self):
        for text in ["not json", '{"items": []}', '{"flags": ["bad"]}']:
            with self.assertRaises(ValueError):
                parse_flags(text)

    def test_only_overlapping_flags_are_kept(self):
        flags = [
            {"type": "text_unreadable", "box": [40, 40, 60, 60], "reason": "small"},
            {"type": "text_unreadable", "box": [500, 500, 520, 520], "reason": "far away"},
            {"type": "face_covered", "box": [40, 40, 30, 30], "reason": "bad box"},
        ]
        kept, dropped = kept_flags(flags, [[32, 32, 64, 64]])
        self.assertEqual([f["box"] for f in kept], [[40, 40, 60, 60]])
        self.assertEqual(dropped, 2)

    def test_score_counts_right_type_and_control_flags(self):
        results = [
            {"pair_id": "pair_01", "kind": "control", "expected_type": None, "kept": []},
            {"pair_id": "pair_02", "kind": "control", "expected_type": None, "kept": [{"type": "other"}]},
            {"pair_id": "pair_03", "kind": "planted", "expected_type": "text_unreadable", "kept": [{"type": "text_unreadable"}]},
            {"pair_id": "pair_04", "kind": "planted", "expected_type": "face_covered", "kept": [{"type": "other"}]},
            {"pair_id": "pair_05", "kind": "planted", "expected_type": "low_contrast", "kept": []},
        ]
        summary = score_run(results)
        self.assertEqual(summary["planted_flagged_right_type"], 1)
        self.assertEqual(summary["planted_hit_pairs"], ["pair_03"])
        self.assertEqual(summary["control_kept_flags"], 1)


if __name__ == "__main__":
    unittest.main()
