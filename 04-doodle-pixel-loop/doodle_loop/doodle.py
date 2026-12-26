"""Draws the original doodle: a simple, asymmetric watering can with legs and one sprout.

It is synthetic geometry drawn by code. It is not a hand drawing and it is not a copyrighted character.
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 512
INK = (20, 20, 20)
PAPER = (255, 255, 255)
LINE = 14
BODY = (150, 200, 330, 340)
LEG_LINES = {
    "leg_back": ((190, 340), (178, 440)),
    "leg_front": ((290, 340), (340, 430)),
}


def draw_doodle() -> Image.Image:
    image = Image.new("RGB", (SIZE, SIZE), PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle(BODY, outline=INK, width=LINE)
    draw.arc((150, 150, 250, 250), start=180, end=360, fill=INK, width=LINE)
    draw.line((330, 262, 412, 192), fill=INK, width=LINE)
    draw.line((260, 200, 262, 138), fill=INK, width=LINE)
    draw.ellipse((222, 108, 260, 142), outline=INK, width=8)
    draw.ellipse((262, 96, 302, 130), outline=INK, width=8)
    for start, end in LEG_LINES.values():
        draw.line((start, end), fill=INK, width=LINE)
    return image


def write_doodle(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    draw_doodle().save(path)
    return path


if __name__ == "__main__":
    print(write_doodle(Path(__file__).resolve().parent.parent / "inputs" / "doodle.png"))
