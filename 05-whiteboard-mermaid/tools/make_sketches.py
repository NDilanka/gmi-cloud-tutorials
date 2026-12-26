"""Draws three fictional whiteboard sketches and writes their answer key. Each box and arrow is drawn with a jittered marker line so it looks hand-drawn. The answer key lists every box and every labeled, directed arrow."""

from __future__ import annotations

import json
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "fixtures" / "sketches"
TRUTH = ROOT / "fixtures" / "truth.json"
W, H = 1280, 960
INK = (28, 58, 140)
PAPER = (251, 250, 246)
FONT = ImageFont.truetype(r"C:\Windows\Fonts\inkfree.ttf", 40)
LABEL_FONT = ImageFont.truetype(r"C:\Windows\Fonts\inkfree.ttf", 34)
PAD_X, PAD_Y = 22, 16

SKETCHES = [
    {
        "id": "sketch_01",
        "title": "Kettle repair intake",
        "nodes": {
            "drop": ("Drop-off", 190, 170),
            "check": ("Check the cord", 560, 170),
            "frayed": ("Cord frayed?", 930, 170),
            "replace": ("Replace cord", 930, 480),
            "heat": ("Test heating", 560, 480),
            "ready": ("Ready for pickup", 560, 790),
        },
        "edges": [
            ("drop", "check", None, None),
            ("check", "frayed", None, None),
            ("frayed", "replace", "yes", (60, 0)),
            ("frayed", "heat", "no", (-30, -30)),
            ("replace", "heat", None, None),
            ("heat", "ready", None, None),
        ],
    },
    {
        "id": "sketch_02",
        "title": "Library book return",
        "nodes": {
            "ret": ("Book returned", 190, 170),
            "scan": ("Scan barcode", 560, 170),
            "over": ("Overdue?", 930, 170),
            "fine": ("Charge fine", 930, 480),
            "shelve": ("Shelve book", 560, 480),
            "done": ("Done", 190, 480),
        },
        "edges": [
            ("ret", "scan", None, None),
            ("scan", "over", None, None),
            ("over", "fine", "yes", (60, 0)),
            ("over", "shelve", "no", (-30, -30)),
            ("fine", "shelve", "paid", (0, 26)),
            ("shelve", "done", None, None),
        ],
    },
    {
        "id": "sketch_03",
        "title": "Sign-up code check",
        "nodes": {
            "signup": ("Sign up", 190, 170),
            "send": ("Send code", 560, 170),
            "correct": ("Code correct?", 930, 170),
            "resend": ("Resend code", 560, 480),
            "plan": ("Choose plan", 930, 480),
            "dash": ("Dashboard", 930, 790),
        },
        "edges": [
            ("signup", "send", None, None),
            ("send", "correct", None, None),
            ("correct", "plan", "yes", (60, 0)),
            ("correct", "resend", "no", (-30, -30)),
            ("resend", "send", "try again", (-100, 0)),
            ("plan", "dash", None, None),
        ],
    },
]


def _wobble(draw: ImageDraw.ImageDraw, p0, p1, rng: random.Random) -> None:
    length = math.dist(p0, p1)
    steps = max(2, int(length / 10))
    points = []
    for i in range(steps + 1):
        t = i / steps
        x = p0[0] + (p1[0] - p0[0]) * t + rng.gauss(0, 1.4)
        y = p0[1] + (p1[1] - p0[1]) * t + rng.gauss(0, 1.4)
        points.append((x, y))
    draw.line(points, fill=INK, width=4, joint="curve")
    draw.line([(x + 0.7, y + 0.5) for x, y in points], fill=INK, width=2)


def _box(draw, cx, cy, hw, hh, rng) -> None:
    corners = [(cx - hw, cy - hh), (cx + hw, cy - hh), (cx + hw, cy + hh), (cx - hw, cy + hh)]
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        over = 6
        a2 = (a[0] + (over if a[0] < b[0] else -over if a[0] > b[0] else 0), a[1] + (over if a[1] < b[1] else -over if a[1] > b[1] else 0))
        _wobble(draw, a2, b, rng)


def _edge_ends(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    dx, dy = bx - ax, by - ay
    length = math.hypot(dx, dy)
    s_a = min(aw / abs(dx) if dx else math.inf, ah / abs(dy) if dy else math.inf)
    s_b = min(bw / abs(dx) if dx else math.inf, bh / abs(dy) if dy else math.inf)
    start = (ax + dx * s_a + dx / length * 8, ay + dy * s_a + dy / length * 8)
    end = (bx - dx * s_b - dx / length * 8, by - dy * s_b - dy / length * 8)
    return start, end


def _arrow(draw, start, end, rng) -> None:
    _wobble(draw, start, end, rng)
    ux, uy = end[0] - start[0], end[1] - start[1]
    norm = math.hypot(ux, uy)
    ux, uy = ux / norm, uy / norm
    for angle in (math.radians(155), math.radians(-155)):
        vx = ux * math.cos(angle) - uy * math.sin(angle)
        vy = ux * math.sin(angle) + uy * math.cos(angle)
        _wobble(draw, end, (end[0] + vx * 22, end[1] + vy * 22), rng)


def draw_sketch(spec: dict, path: Path, seed: int) -> None:
    rng = random.Random(seed)
    image = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(image)
    boxes = {}
    for key, (label, cx, cy) in spec["nodes"].items():
        left, top, right, bottom = draw.textbbox((0, 0), label, font=FONT)
        hw = (right - left) / 2 + PAD_X
        hh = (bottom - top) / 2 + PAD_Y
        boxes[key] = (cx, cy, hw, hh)
        _box(draw, cx, cy, hw, hh, rng)
    for key, (label, cx, cy) in spec["nodes"].items():
        draw.text((cx + rng.uniform(-2, 2), cy + rng.uniform(-2, 2)), label, font=FONT, fill=INK, anchor="mm")
    for src, dst, label, offset in spec["edges"]:
        start, end = _edge_ends(boxes[src], boxes[dst])
        _arrow(draw, start, end, rng)
        if label:
            mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
            ox, oy = offset if offset else (0, -26)
            draw.text((mx + ox, my + oy), label, font=LABEL_FONT, fill=INK, anchor="mm")
    image.save(path, optimize=True)


def truth_for(spec: dict) -> dict:
    ids = {key: f"N{i}" for i, key in enumerate(spec["nodes"], start=1)}
    return {
        "id": spec["id"],
        "title": spec["title"],
        "nodes": [{"id": ids[key], "label": label} for key, (label, _, _) in spec["nodes"].items()],
        "edges": [{"from": ids[s], "to": ids[d], "label": lab} for s, d, lab, _ in spec["edges"]],
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    answer = {"sketches": []}
    for index, spec in enumerate(SKETCHES):
        draw_sketch(spec, OUT / f"{spec['id']}.png", seed=100 + index)
        answer["sketches"].append(truth_for(spec))
        print(f"wrote {spec['id']}.png nodes={len(spec['nodes'])} edges={len(spec['edges'])}")
    TRUTH.write_text(json.dumps(answer, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {TRUTH.name}")


if __name__ == "__main__":
    main()
