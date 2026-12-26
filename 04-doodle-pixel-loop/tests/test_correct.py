import unittest
from pathlib import Path

from PIL import Image

from doodle_loop.correct import ANCHOR_ROW, correct, leg_cells
from doodle_loop.doodle import draw_doodle
from doodle_loop.render import GRID, hex_to_rgb

ROOT = Path(__file__).resolve().parent.parent
PALETTE = ["#FFFFFF", "#000000"]
MOVES = [{"part": "leg_back", "dx": 4, "dy": -2}, {"part": "leg_front", "dx": -4, "dy": 2}]


class CorrectTests(unittest.TestCase):
    def test_drawing_is_unchanged(self):
        saved = Image.open(ROOT / "inputs" / "doodle.png").convert("RGB")
        self.assertEqual(draw_doodle().tobytes(), saved.tobytes())

    def test_legs_are_found_below_the_body_and_do_not_overlap(self):
        legs = leg_cells()
        self.assertEqual(set(legs), {"leg_back", "leg_front"})
        for cells in legs.values():
            self.assertTrue(cells)
            self.assertTrue(all(y >= ANCHOR_ROW for _, y in cells))
        self.assertFalse(legs["leg_back"] & legs["leg_front"])

    def test_every_ink_cell_below_the_body_belongs_to_a_leg(self):
        _, report = correct(draw_doodle(), PALETTE, MOVES)
        self.assertEqual(report["unmoved_ink_below_body"], 0)

    def test_only_leg_pixels_change(self):
        _, report = correct(draw_doodle(), PALETTE, MOVES)
        self.assertGreater(report["changed_pixels"], 0)
        self.assertEqual(report["changed_outside_leg_zone"], 0)
        self.assertEqual(report["changed_in_fixed_rows"], 0)

    def test_top_rows_stay_and_feet_move_by_the_offset(self):
        _, report = correct(draw_doodle(), PALETTE, MOVES)
        self.assertTrue(report["top_rows_unchanged"])
        self.assertEqual(report["legs"]["leg_back"]["foot_row_after"] - report["legs"]["leg_back"]["foot_row_before"], -2)
        self.assertEqual(report["legs"]["leg_front"]["foot_row_after"] - report["legs"]["leg_front"]["foot_row_before"], 2)

    def test_moved_legs_stay_connected(self):
        _, report = correct(draw_doodle(), PALETTE, MOVES)
        for name, leg in report["legs"].items():
            self.assertTrue(leg["connected_before"], name)
            self.assertTrue(leg["connected_after"], name)

    def test_moves_for_the_body_are_not_applied(self):
        _, report = correct(draw_doodle(), PALETTE, [{"part": "can_body", "dx": 3, "dy": 0}])
        self.assertEqual(report["changed_pixels"], 0)
        self.assertTrue(any("not applied" in note for note in report["notes"]))

    def test_frames_are_64_square_with_two_colours(self):
        frames, _ = correct(draw_doodle(), PALETTE, MOVES)
        for frame in frames:
            self.assertEqual(frame.size, (GRID, GRID))
        colours = {colour for frame in frames for _, colour in frame.getcolors(GRID * GRID)}
        self.assertLessEqual(len(colours), 2)


if __name__ == "__main__":
    unittest.main()
