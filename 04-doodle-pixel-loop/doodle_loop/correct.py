"""Local leg correction for the pixel loop, used when leg boxes miss the drawing.

The leg positions come from the drawing's own line coordinates in doodle.py, not from the model. Rows above the body's
bottom edge stay fixed. Each leg keeps its top point on the body and its foot moves by the model's suggested offset,
so the leg is redrawn as one line from the same top point to the moved foot, at the drawing's width and pixelation.
Offsets are used as returned, with no scaling. Nothing here calls a model. Wherever this output is shown it is labelled as
a local correction.
"""

from __future__ import annotations

from PIL import Image, ImageDraw

from .doodle import BODY, LEG_LINES, LINE, SIZE
from .render import BACKGROUND_LUMA, GRID, _luma, hex_to_rgb

BLOCK = SIZE // GRID
ANCHOR_ROW = BODY[3] // BLOCK + 1


def _leg_ink(start: tuple[int, int], end: tuple[int, int]) -> set[tuple[int, int]]:
    image = Image.new("RGB", (SIZE, SIZE), (255, 255, 255))
    ImageDraw.Draw(image).line((start, end), fill=(0, 0, 0), width=LINE)
    small = image.resize((GRID, GRID), Image.Resampling.BOX)
    return {(x, y) for y in range(ANCHOR_ROW, GRID) for x in range(GRID) if _luma(small.getpixel((x, y))) <= BACKGROUND_LUMA}


def leg_cells() -> dict[str, set[tuple[int, int]]]:
    return {name: _leg_ink(start, end) for name, (start, end) in LEG_LINES.items()}


def _connected(cells: set[tuple[int, int]]) -> bool:
    if not cells:
        return False
    remaining = set(cells)
    stack = [remaining.pop()]
    while stack:
        x, y = stack.pop()
        for nx in (x - 1, x, x + 1):
            for ny in (y - 1, y, y + 1):
                if (nx, ny) in remaining:
                    remaining.discard((nx, ny))
                    stack.append((nx, ny))
    return not remaining


def correct(source: Image.Image, palette: list[str], moves: list[dict]) -> tuple[list[Image.Image], dict]:
    if len(palette) < 2:
        raise ValueError("palette needs a background and an ink colour")
    background, ink = hex_to_rgb(palette[0]), hex_to_rgb(palette[1])
    small = source.convert("RGB").resize((GRID, GRID), Image.Resampling.BOX)
    ink_cells = {(x, y) for y in range(GRID) for x in range(GRID) if _luma(small.getpixel((x, y))) <= BACKGROUND_LUMA}
    legs = leg_cells()
    leg_all = set().union(*legs.values())
    unmoved = sorted(cell for cell in ink_cells if cell[1] >= ANCHOR_ROW and cell not in leg_all)

    frame1 = Image.new("RGB", (GRID, GRID), background)
    for x, y in ink_cells:
        frame1.putpixel((x, y), ink)
    frame2 = frame1.copy()
    for x, y in leg_all:
        frame2.putpixel((x, y), background)

    notes: list[str] = []
    offsets: dict[str, tuple[int, int]] = {}
    for move in moves:
        if move["part"] in LEG_LINES:
            offsets[move["part"]] = (move["dx"], move["dy"])
        else:
            notes.append(f"move for {move['part']} not applied: only the legs move in this correction")

    after_legs: dict[str, set[tuple[int, int]]] = {}
    legs_report: dict[str, dict] = {}
    for name, (start, end) in LEG_LINES.items():
        dx, dy = offsets.get(name, (0, 0))
        after = legs[name] if (dx, dy) == (0, 0) else _leg_ink(start, (end[0] + dx * BLOCK, end[1] + dy * BLOCK))
        after_legs[name] = after
        for x, y in after:
            frame2.putpixel((x, y), ink)
        before_rows = [y for _, y in legs[name]]
        after_rows = [y for _, y in after]
        legs_report[name] = {
            "cells_before": len(legs[name]),
            "cells_after": len(after),
            "top_row_before": min(before_rows),
            "top_row_after": min(after_rows),
            "foot_row_before": max(before_rows),
            "foot_row_after": max(after_rows),
            "connected_before": _connected(legs[name]),
            "connected_after": _connected(after),
        }

    zone = leg_all | set().union(*after_legs.values())
    changed = [(x, y) for y in range(GRID) for x in range(GRID) if frame1.getpixel((x, y)) != frame2.getpixel((x, y))]
    report = {
        "method": "local leg correction from the drawing's own leg coordinates; not GMI output for the legs",
        "anchor_row": ANCHOR_ROW,
        "legs": legs_report,
        "offsets_applied": {name: {"dx": dx, "dy": dy, "scale": 1.0} for name, (dx, dy) in offsets.items()},
        "top_rows_unchanged": all(v["top_row_before"] == v["top_row_after"] for v in legs_report.values()),
        "changed_pixels": len(changed),
        "changed_in_leg_zone": sum(1 for cell in changed if cell in zone),
        "changed_outside_leg_zone": sum(1 for cell in changed if cell not in zone),
        "changed_in_fixed_rows": sum(1 for cell in changed if cell[1] < ANCHOR_ROW),
        "unmoved_ink_below_body": len(unmoved),
        "notes": notes,
    }
    return [frame1, frame2], report
