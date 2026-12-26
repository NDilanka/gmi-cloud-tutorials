import unittest

from PIL import Image, ImageDraw

from thumb_check.diff import boxes_overlap, changed_boxes, largest_difference, threshold_from_resave


def flat(colour=(10, 20, 30), size=(128, 96)):
    return Image.new("RGB", size, colour)


class DiffTests(unittest.TestCase):
    def test_identical_images_have_no_boxes(self):
        self.assertEqual(changed_boxes(flat(), flat(), threshold=5), [])

    def test_change_below_threshold_is_ignored(self):
        self.assertEqual(changed_boxes(flat(), flat((15, 20, 30)), threshold=10), [])

    def test_one_changed_cell_gives_one_box(self):
        after = flat()
        ImageDraw.Draw(after).rectangle((32, 32, 63, 63), fill=(200, 200, 200))
        self.assertEqual(changed_boxes(flat(), after, threshold=10), [[32, 32, 64, 64]])

    def test_diagonal_neighbours_merge(self):
        after = flat()
        draw = ImageDraw.Draw(after)
        draw.rectangle((0, 0, 31, 31), fill=(200, 200, 200))
        draw.rectangle((32, 32, 63, 63), fill=(200, 200, 200))
        self.assertEqual(changed_boxes(flat(), after, threshold=10), [[0, 0, 64, 64]])

    def test_separate_regions_stay_separate(self):
        after = flat()
        draw = ImageDraw.Draw(after)
        draw.rectangle((0, 0, 31, 31), fill=(200, 200, 200))
        draw.rectangle((96, 64, 127, 95), fill=(200, 200, 200))
        self.assertEqual(changed_boxes(flat(), after, threshold=10), [[0, 0, 32, 32], [96, 64, 128, 96]])

    def test_a_few_changed_pixels_in_a_cell_do_not_count(self):
        after = flat()
        draw = ImageDraw.Draw(after)
        for x in range(4):
            draw.point((x, 0), fill=(200, 200, 200))
        self.assertEqual(changed_boxes(flat(), after, threshold=10), [])

    def test_threshold_is_largest_resave_difference_plus_one(self):
        resaved = flat((17, 20, 30))
        self.assertEqual(largest_difference(flat(), resaved), 7)
        self.assertEqual(threshold_from_resave(flat(), resaved), 8)

    def test_touching_edges_do_not_overlap(self):
        self.assertFalse(boxes_overlap([0, 0, 10, 10], [10, 10, 20, 20]))
        self.assertTrue(boxes_overlap([0, 0, 11, 11], [10, 10, 20, 20]))


if __name__ == "__main__":
    unittest.main()
