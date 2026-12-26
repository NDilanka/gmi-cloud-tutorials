import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

from doodle_loop.doodle import draw_doodle
from doodle_loop.render import (GRID, compare, distinct_colours, gif_mismatch, ink_cells, measure, parse_suggestion, render, render_offline, write_gif)

SUGGESTION = {
    "palette": ["#FFFFFF", "#101010", "#E07020", "#2060C0"],
    "parts": [
        {"name": "can_body", "bbox": [150, 200, 330, 340], "colour": 2},
        {"name": "leg_back", "bbox": [170, 330, 200, 450], "colour": 3},
        {"name": "leg_front", "bbox": [280, 330, 350, 440], "colour": 3},
    ],
    "moves": [{"part": "leg_front", "dx": 2, "dy": -1}],
}


class RenderTests(unittest.TestCase):
    def test_offline_frame_two_is_frame_one_shifted_one_pixel(self):
        frame1, frame2 = render_offline(draw_doodle())
        self.assertEqual(frame1.size, (GRID, GRID))
        for y in range(GRID):
            for x in range(GRID - 1):
                self.assertEqual(frame2.getpixel((x + 1, y)), frame1.getpixel((x, y)))

    def test_palette_at_most_sixteen_and_gif_reads_back_exactly(self):
        frames = render_offline(draw_doodle())
        self.assertLessEqual(distinct_colours(frames), 16)
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "loop.gif"
            write_gif(frames, path)
            mismatched, count = gif_mismatch(frames, path)
        self.assertEqual((mismatched, count), (0, 2))

    def test_suggestion_render_is_deterministic(self):
        source = draw_doodle()
        first = [f.tobytes() for f in render(source, SUGGESTION)]
        second = [f.tobytes() for f in render(source, SUGGESTION)]
        self.assertEqual(first, second)

    def test_only_the_moved_part_changes(self):
        frame1, frame2 = render(draw_doodle(), SUGGESTION)
        x1, x2 = 280 // 8, (350 - 1) // 8
        y1, y2 = 330 // 8, (440 - 1) // 8
        changed = [(x, y) for y in range(GRID) for x in range(GRID) if frame1.getpixel((x, y)) != frame2.getpixel((x, y))]
        self.assertTrue(changed)
        for x, y in changed:
            self.assertTrue(x1 <= x <= x2 + 2 and y1 - 1 <= y <= y2, (x, y))

    def test_clamps_and_drops_are_recorded(self):
        text = (
            '{"palette": [{"name": "white", "hex": "#FFFFFF"}, {"name": "bad", "hex": "#GGGGGG"}, {"name": "black", "hex": "#000000"}], '
            '"parts": [{"name": "can_body", "bbox": [0, 0, 100, 100], "colour": 1}, {"name": "tail", "bbox": [0, 0, 10, 10]}, '
            '{"name": "spout", "bbox": [600, 0, 700, 10]}], '
            '"moves": [{"part": "can_body", "dx": 9, "dy": -20}, {"part": "spout", "dx": 1, "dy": 1}]}'
        )
        suggestion, notes = parse_suggestion(text)
        self.assertEqual(suggestion["palette"], ["#FFFFFF", "#000000"])
        self.assertEqual(suggestion["moves"], [{"part": "can_body", "dx": 6, "dy": -6}])
        self.assertTrue(any("clamped" in n for n in notes))
        self.assertTrue(any("not a #RRGGBB colour" in n for n in notes))
        self.assertTrue(any("unknown name" in n for n in notes))
        self.assertTrue(any("bbox" in n for n in notes))

    def test_one_palette_colour_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_suggestion('{"palette": [{"name": "white", "hex": "#FFFFFF"}], "parts": [], "moves": []}')

    def test_fenced_reply_is_accepted(self):
        text = '```json\n{"palette": [{"name": "white", "hex": "#FFFFFF"}, {"name": "black", "hex": "#000000"}], "parts": [], "moves": []}\n```'
        suggestion, _ = parse_suggestion(text)
        self.assertEqual(suggestion["palette"], ["#FFFFFF", "#000000"])

    def test_height_measure_and_compare(self):
        frame = Image.new("RGB", (64, 64), (255, 255, 255))
        ImageDraw.Draw(frame).rectangle((10, 10, 19, 29), fill=(0, 0, 0))
        self.assertEqual(measure(frame)["ink_height_px"], 20)
        shorter = Image.new("RGB", (64, 64), (255, 255, 255))
        ImageDraw.Draw(shorter).rectangle((10, 10, 19, 19), fill=(0, 0, 0))
        self.assertEqual(compare(frame, shorter)["height_difference_percent"], 50.0)

    def test_boxes_that_miss_the_legs_cover_no_ink(self):
        suggestion = {
            "palette": ["#FFFFFF", "#000000"],
            "parts": [
                {"name": "can_body", "bbox": [150, 250, 400, 450], "colour": 1},
                {"name": "leg_back", "bbox": [150, 450, 250, 512], "colour": 1},
            ],
            "moves": [{"part": "leg_back", "dx": 4, "dy": -2}],
        }
        counts = ink_cells(draw_doodle(), suggestion)
        self.assertGreater(counts["can_body"], 0)
        self.assertEqual(counts["leg_back"], 0)

    def test_identical_frames_store_as_one_gif_frame_and_are_reported(self):
        frame = render_offline(draw_doodle())[0]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "still.gif"
            write_gif([frame, frame], path)
            self.assertEqual(gif_mismatch([frame, frame], path), (0, 1))

    def test_one_channel_change_is_measured(self):
        frame = Image.new("RGB", (64, 64), (255, 255, 255))
        nudged = frame.copy()
        nudged.putpixel((5, 5), (254, 255, 255))
        self.assertEqual(compare(frame, nudged)["changed_pixels"], 1)


if __name__ == "__main__":
    unittest.main()
