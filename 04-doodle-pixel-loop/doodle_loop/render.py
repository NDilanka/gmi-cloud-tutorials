"""Local, deterministic renderer for the pixel loop. The renderer draws every pixel.

Offline preview (no suggestion): the doodle is pixelated to 64 by 64 and reduced to at most 16 colours, and frame 2 is the
same sprite shifted one pixel to the right. Nothing here is model output.

Suggestion route: a validated palette and bounded part moves from a saved reply colour the parts of the doodle and move the
named parts for frame 2. Offsets are clamped to the limit below and every clamp is recorded in the notes.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from PIL import Image

GRID = 64
SOURCE = 512
BLOCK = SOURCE // GRID
MAX_OFFSET = 6
MAX_PALETTE = 16
BACKGROUND_LUMA = 200
LOOP_MS = 500
PART_NAMES = ("can_body", "handle", "spout", "sprout", "leg_back", "leg_front")
HEX = re.compile(r"^#[0-9A-Fa-f]{6}$")


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _luma(rgb: tuple[int, int, int]) -> float:
    r, g, b = rgb
    return 0.299 * r + 0.587 * g + 0.114 * b


def hex_to_rgb(text: str) -> tuple[int, int, int]:
    return tuple(int(text[i : i + 2], 16) for i in (1, 3, 5))


def parse_suggestion(text: str) -> tuple[dict, list[str]]:
    """Validates a chat reply. Returns the cleaned suggestion and the notes on anything dropped or clamped.

    Raises ValueError when the reply is not a JSON object or has fewer than two valid palette colours.
    """
    body = text.strip()
    if body.startswith("```"):
        body = body.split("\n", 1)[1] if "\n" in body else ""
        body = body.rsplit("```", 1)[0].strip()
    raw = json.loads(body)
    if not isinstance(raw, dict):
        raise ValueError("reply is not a JSON object")
    notes: list[str] = []
    palette: list[str] = []
    for item in raw.get("palette") or []:
        value = item.get("hex") if isinstance(item, dict) else None
        if isinstance(value, str) and HEX.match(value):
            palette.append(value.upper())
        else:
            notes.append(f"dropped palette entry {value!r}: not a #RRGGBB colour")
    if len(palette) > MAX_PALETTE:
        notes.append(f"palette cut from {len(palette)} to {MAX_PALETTE} colours")
        palette = palette[:MAX_PALETTE]
    if len(palette) < 2:
        raise ValueError("palette has fewer than two valid colours")
    if _luma(hex_to_rgb(palette[0])) < BACKGROUND_LUMA:
        notes.append("palette[0] is not a light colour; it is still used as the background")
    parts: list[dict] = []
    for item in raw.get("parts") or []:
        name = item.get("name") if isinstance(item, dict) else None
        if name not in PART_NAMES:
            notes.append(f"dropped part {name!r}: unknown name")
            continue
        box = item.get("bbox")
        if not (
            isinstance(box, list)
            and len(box) == 4
            and all(_is_int(v) for v in box)
            and 0 <= box[0] < box[2] <= SOURCE
            and 0 <= box[1] < box[3] <= SOURCE
        ):
            notes.append(f"dropped part {name}: bbox is not four integers inside the {SOURCE} px image")
            continue
        colour = item.get("colour")
        if not (_is_int(colour) and 0 <= colour < len(palette)):
            notes.append(f"part {name}: colour index is not in the palette, so ink is used")
            colour = None
        parts.append({"name": name, "bbox": box, "colour": colour})
    names = [p["name"] for p in parts]
    moves: list[dict] = []
    seen: set[str] = set()
    for item in raw.get("moves") or []:
        part = item.get("part") if isinstance(item, dict) else None
        if part not in names:
            notes.append(f"dropped move {part!r}: that part is not in parts")
            continue
        if part in seen:
            notes.append(f"dropped a second move for {part}")
            continue
        dx, dy = item.get("dx"), item.get("dy")
        if not (_is_int(dx) and _is_int(dy)):
            notes.append(f"dropped move for {part}: offsets are not integers")
            continue
        cdx = max(-MAX_OFFSET, min(MAX_OFFSET, dx))
        cdy = max(-MAX_OFFSET, min(MAX_OFFSET, dy))
        if (cdx, cdy) != (dx, dy):
            notes.append(f"clamped move for {part} from ({dx}, {dy}) to ({cdx}, {cdy})")
        seen.add(part)
        moves.append({"part": part, "dx": cdx, "dy": cdy})
    return {"palette": palette, "parts": parts, "moves": moves}, notes


def pixelate(source: Image.Image) -> Image.Image:
    return source.convert("RGB").resize((GRID, GRID), Image.Resampling.BOX)


def _cell_box(box: list[int]) -> tuple[int, int, int, int]:
    return box[0] // BLOCK, box[1] // BLOCK, (box[2] - 1) // BLOCK, (box[3] - 1) // BLOCK


def _labels(small: Image.Image, parts: list[dict]) -> list[list[int]]:
    """-1 for background, -2 for ink outside every part, otherwise the index of the first part whose box holds the cell."""
    boxes = [_cell_box(p["bbox"]) for p in parts]
    labels = [[-1] * GRID for _ in range(GRID)]
    for y in range(GRID):
        for x in range(GRID):
            if _luma(small.getpixel((x, y))) > BACKGROUND_LUMA:
                continue
            labels[y][x] = -2
            for index, (x1, y1, x2, y2) in enumerate(boxes):
                if x1 <= x <= x2 and y1 <= y <= y2:
                    labels[y][x] = index
                    break
    return labels


def render(source: Image.Image, suggestion: dict) -> list[Image.Image]:
    small = pixelate(source)
    palette = [hex_to_rgb(h) for h in suggestion["palette"]]
    background, ink = palette[0], palette[1]
    parts = suggestion["parts"]
    labels = _labels(small, parts)
    colour_of = [palette[p["colour"]] if p["colour"] is not None else ink for p in parts]
    frame1 = Image.new("RGB", (GRID, GRID), background)
    for y in range(GRID):
        for x in range(GRID):
            index = labels[y][x]
            if index == -1:
                continue
            frame1.putpixel((x, y), ink if index == -2 else colour_of[index])
    names = [p["name"] for p in parts]
    moved = {names.index(m["part"]): m for m in suggestion["moves"]}
    cells = [(x, y, labels[y][x]) for y in range(GRID) for x in range(GRID) if labels[y][x] in moved]
    frame2 = frame1.copy()
    for x, y, _ in cells:
        frame2.putpixel((x, y), background)
    for x, y, index in cells:
        nx, ny = x + moved[index]["dx"], y + moved[index]["dy"]
        if 0 <= nx < GRID and 0 <= ny < GRID:
            frame2.putpixel((nx, ny), frame1.getpixel((x, y)))
    return [frame1, frame2]


def render_offline(source: Image.Image) -> list[Image.Image]:
    small = pixelate(source)
    reduced = small.quantize(colors=MAX_PALETTE, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert("RGB")
    background = max(reduced.getcolors(GRID * GRID))[1]
    frame2 = Image.new("RGB", (GRID, GRID), background)
    frame2.paste(reduced, (1, 0))
    return [reduced, frame2]


def ink_cells(source: Image.Image, suggestion: dict) -> dict[str, int]:
    """Ink cells inside each part's box on the 64 by 64 grid, by part name."""
    small = pixelate(source)
    counts: dict[str, int] = {}
    for part in suggestion["parts"]:
        x1, y1, x2, y2 = _cell_box(part["bbox"])
        inside = [small.getpixel((x, y)) for y in range(y1, y2 + 1) for x in range(x1, x2 + 1)]
        counts[part["name"]] = sum(1 for colour in inside if _luma(colour) <= BACKGROUND_LUMA)
    return counts


def measure(frame: Image.Image) -> dict:
    rgb = frame.convert("RGB")
    colours = rgb.getcolors(GRID * GRID)
    background = max(colours)[1]
    inked = [(x, y) for y in range(rgb.height) for x in range(rgb.width) if rgb.getpixel((x, y)) != background]
    box = None
    if inked:
        box = (min(x for x, _ in inked), min(y for _, y in inked), max(x for x, _ in inked) + 1, max(y for _, y in inked) + 1)
    return {
        "size": list(frame.size),
        "background": "#%02X%02X%02X" % background,
        "distinct_colours": len(colours),
        "ink_bbox": list(box) if box else None,
        "ink_height_px": box[3] - box[1] if box else 0,
        "ink_width_px": box[2] - box[0] if box else 0,
    }


def _changed_pixels(a: Image.Image, b: Image.Image) -> int:
    first, second = a.convert("RGB").tobytes(), b.convert("RGB").tobytes()
    return sum(1 for i in range(0, len(first), 3) if first[i : i + 3] != second[i : i + 3])


def compare(frame1: Image.Image, frame2: Image.Image) -> dict:
    h1, h2 = measure(frame1)["ink_height_px"], measure(frame2)["ink_height_px"]
    percent = abs(h1 - h2) / max(h1, h2) * 100 if max(h1, h2) else 0.0
    changed = _changed_pixels(frame1, frame2)
    return {"height_1_px": h1, "height_2_px": h2, "height_difference_percent": round(percent, 2), "changed_pixels": changed}


def distinct_colours(frames: list[Image.Image]) -> int:
    seen: set[tuple[int, int, int]] = set()
    for frame in frames:
        seen.update(colour for _, colour in frame.convert("RGB").getcolors(GRID * GRID))
    return len(seen)


def write_gif(frames: list[Image.Image], path: Path) -> None:
    montage = Image.new("RGB", (GRID * len(frames), GRID))
    for index, frame in enumerate(frames):
        montage.paste(frame, (index * GRID, 0))
    shared = montage.quantize(colors=MAX_PALETTE, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    shared_frames = [frame.quantize(palette=shared, dither=Image.Dither.NONE) for frame in frames]
    path.parent.mkdir(parents=True, exist_ok=True)
    shared_frames[0].save(path, save_all=True, append_images=shared_frames[1:], duration=LOOP_MS, loop=0, disposal=2)


def gif_mismatch(frames: list[Image.Image], path: Path) -> tuple[int, int]:
    """Pixels that differ between the frames and the GIF as read back, and the GIF's frame count."""
    mismatched = 0
    with Image.open(path) as gif:
        count = gif.n_frames
        for index, frame in enumerate(frames[:count]):
            gif.seek(index)
            mismatched += _changed_pixels(gif, frame)
    return mismatched, count


def enlarge(frame: Image.Image, factor: int = 8) -> Image.Image:
    return frame.resize((frame.width * factor, frame.height * factor), Image.Resampling.NEAREST)
