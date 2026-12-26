"""Draws five synthetic thumbnail pairs from one base design. The channel and title are fictional, and the face is a cartoon."""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFont

W, H = 1280, 720
TOP_COLOUR = (18, 52, 86)
BOTTOM_COLOUR = (30, 120, 130)
GREY_TOP = (150, 158, 166)
GREY_BOTTOM = (168, 174, 180)
TITLE_LINES = ("Build a Pixel Game", "in 10 Minutes")
TITLE_X, TITLE_Y = 70, 230
TITLE_SIZE = 80
SHRUNK_SIZE = 22
TITLE_COLOUR = (245, 245, 245)
FACE_BOX = (930, 180, 1230, 480)
BADGE_CENTRE = (1120, 300)
BADGE_RADIUS = 90
FONT_BOLD = Path(r"C:\Windows\Fonts\arialbd.ttf")
FONT_REGULAR = Path(r"C:\Windows\Fonts\arial.ttf")

PAIRS = [
    {"id": "pair_01", "kind": "control", "change": "resaved_png", "expected_type": None},
    {"id": "pair_02", "kind": "control", "change": "brightness_5pct", "expected_type": None},
    {"id": "pair_03", "kind": "planted", "change": "title_shrunk", "expected_type": "text_unreadable"},
    {"id": "pair_04", "kind": "planted", "change": "badge_over_face", "expected_type": "face_covered"},
    {"id": "pair_05", "kind": "planted", "change": "low_contrast", "expected_type": "low_contrast"},
]


def _font(path: Path, size: int):
    """Arial when Windows has it. Otherwise Pillow's built-in font at the same size."""
    if path.is_file():
        return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


def _gradient(top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    image = Image.new("RGB", (W, H))
    draw = ImageDraw.Draw(image)
    for y in range(H):
        t = y / (H - 1)
        colour = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (W, y)], fill=colour)
    return image


def render(variant: str = "base") -> Image.Image:
    top, bottom = (GREY_TOP, GREY_BOTTOM) if variant == "low_contrast" else (TOP_COLOUR, BOTTOM_COLOUR)
    image = _gradient(top, bottom)
    draw = ImageDraw.Draw(image)
    size = SHRUNK_SIZE if variant == "title_shrunk" else TITLE_SIZE
    title_font = _font(FONT_BOLD, size)
    y = TITLE_Y
    for line in TITLE_LINES:
        draw.text((TITLE_X, y), line, font=title_font, fill=TITLE_COLOUR)
        y += int(size * 1.25)
    draw.ellipse(FACE_BOX, fill=(240, 196, 160))
    draw.ellipse((1028, 282, 1052, 306), fill=(40, 30, 30))
    draw.ellipse((1108, 282, 1132, 306), fill=(40, 30, 30))
    draw.arc((1030, 340, 1130, 400), start=20, end=160, fill=(120, 40, 40), width=8)
    draw.text((TITLE_X, 560), "Pixel Pantry | Episode 3", font=_font(FONT_REGULAR, 36), fill=(200, 230, 235))
    if variant == "badge_over_face":
        cx, cy = BADGE_CENTRE
        draw.ellipse((cx - BADGE_RADIUS, cy - BADGE_RADIUS, cx + BADGE_RADIUS, cy + BADGE_RADIUS), fill=(255, 205, 40))
        draw.text((cx, cy), "NEW", font=_font(FONT_BOLD, 44), fill=(20, 20, 20), anchor="mm")
    return image


def write_pairs(out_dir: Path) -> list[dict]:
    out_dir.mkdir(parents=True, exist_ok=True)
    base = render("base")
    manifest = []
    for pair in PAIRS:
        change = pair["change"]
        if change == "resaved_png":
            after = base.convert("P", palette=Image.Palette.ADAPTIVE, colors=256).convert("RGB")
        elif change == "brightness_5pct":
            after = ImageEnhance.Brightness(base).enhance(1.05)
        else:
            after = render(change)
        before_name, after_name = f"{pair['id']}_before.png", f"{pair['id']}_after.png"
        base.save(out_dir / before_name)
        after.save(out_dir / after_name)
        manifest.append({**pair, "before": before_name, "after": after_name})
    (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest
