"""Pixel diff for one before and after thumbnail: a noise threshold, changed cells, merged boxes and an annotated PNG.

The rules are fixed before any model run:
- The threshold is the largest per-pixel channel difference on the re-saved control pair, plus one.
- The image is cut into CELL-pixel cells. A cell is changed when at least MIN_CHANGED_PIXELS of its pixels pass the threshold.
- Changed cells that touch, corners included, merge into one box.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

CELL = 32
MIN_CHANGED_PIXELS = 16
BOX_COLOUR = (255, 40, 40)


def channel_max_diff(before: Image.Image, after: Image.Image) -> Image.Image:
    diff = ImageChops.difference(before.convert("RGB"), after.convert("RGB"))
    red, green, blue = diff.split()
    return ImageChops.lighter(ImageChops.lighter(red, green), blue)


def largest_difference(before: Image.Image, after: Image.Image) -> int:
    return channel_max_diff(before, after).getextrema()[1]


def threshold_from_resave(before: Image.Image, resaved: Image.Image) -> int:
    return largest_difference(before, resaved) + 1


def changed_boxes(before: Image.Image, after: Image.Image, threshold: int) -> list[list[int]]:
    mask = channel_max_diff(before, after).point(lambda value: 255 if value > threshold else 0)
    width, height = mask.size
    columns = -(-width // CELL)
    rows = -(-height // CELL)
    changed: set[tuple[int, int]] = set()
    for row in range(rows):
        for column in range(columns):
            cell = (column * CELL, row * CELL, min(width, (column + 1) * CELL), min(height, (row + 1) * CELL))
            if mask.crop(cell).histogram()[255] >= MIN_CHANGED_PIXELS:
                changed.add((column, row))
    boxes: list[list[int]] = []
    seen: set[tuple[int, int]] = set()
    for start in sorted(changed):
        if start in seen:
            continue
        seen.add(start)
        stack, members = [start], []
        while stack:
            column, row = stack.pop()
            members.append((column, row))
            for dc in (-1, 0, 1):
                for dr in (-1, 0, 1):
                    neighbour = (column + dc, row + dr)
                    if neighbour in changed and neighbour not in seen:
                        seen.add(neighbour)
                        stack.append(neighbour)
        left = min(c for c, _ in members) * CELL
        top = min(r for _, r in members) * CELL
        right = min(width, (max(c for c, _ in members) + 1) * CELL)
        bottom = min(height, (max(r for _, r in members) + 1) * CELL)
        boxes.append([left, top, right, bottom])
    return boxes


def boxes_overlap(a: list[int], b: list[int]) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def annotate(after: Image.Image, boxes: list[list[int]], path: Path) -> None:
    image = after.convert("RGB").copy()
    draw = ImageDraw.Draw(image)
    for box in boxes:
        draw.rectangle(box, outline=BOX_COLOUR, width=4)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)
