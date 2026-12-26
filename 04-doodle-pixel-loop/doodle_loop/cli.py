"""Command line for the pixel loop, offline: the local preview, a render from the saved reply, and the local leg correction.

No model is called. fixtures/replies/suggestion.json was written by hand for this demo.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

from .correct import correct as correct_legs
from .render import compare, distinct_colours, enlarge, gif_mismatch, ink_cells, measure, parse_suggestion, render, render_offline, write_gif

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "inputs" / "doodle.png"
REPLY = ROOT / "fixtures" / "replies" / "suggestion.json"
OUT = ROOT / "out"
OFFLINE_LABEL = "OFFLINE PREVIEW. Local code only: the doodle pixelated to 64 by 64, reduced to 16 colours, with frame 2 shifted one pixel."
SUGGESTED_LABEL = "SYNTHETIC REPLY ROUTE. Palette and moves come from fixtures/replies/suggestion.json, written by hand for this demo. Local code drew the frames."
CORRECTED_LABEL = (
    "LOCAL CORRECTION. Palette and leg offsets come from fixtures/replies/suggestion.json, written by hand for this demo. "
    "Legs are placed from the drawing's own coordinates. Not model output."
)


def _write_set(folder: Path, frames: list[Image.Image], label: str, notes: list[str]) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    for index, frame in enumerate(frames, 1):
        frame.save(folder / f"frame_{index}_64.png")
        enlarge(frame).save(folder / f"frame_{index}_512.png")
    gif_path = folder / "loop.gif"
    write_gif(frames, gif_path)
    mismatched, gif_frames = gif_mismatch(frames, gif_path)
    report = {
        "label": label,
        "checks": {
            "both_frames_64x64": all(f.size == (64, 64) for f in frames),
            "distinct_colours_across_frames_at_most_16": distinct_colours(frames) <= 16,
            "gif_frames_match_source_frames": mismatched == 0 and gif_frames == len(frames),
        },
        "distinct_colours_across_frames": distinct_colours(frames),
        "frames": [measure(f) for f in frames],
        "frame_compare": compare(frames[0], frames[1]),
        "gif": {"frames": gif_frames, "pixels_differing_from_source": mismatched, "loop": 0, "duration_ms": 500},
        "notes": notes,
    }
    (folder / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def _load_reply() -> tuple[dict, list[str]]:
    return parse_suggestion(REPLY.read_text(encoding="utf-8"))


def _overlap(a: list[int], b: list[int]) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _box_check(source: Image.Image, suggestion: dict) -> list[dict]:
    counts = ink_cells(source, suggestion)
    rows = []
    for part in suggestion["parts"]:
        overlaps = [other["name"] for other in suggestion["parts"] if other is not part and _overlap(part["bbox"], other["bbox"])]
        rows.append({"name": part["name"], "bbox": part["bbox"], "ink_cells_inside": counts[part["name"]], "overlaps": overlaps})
    return rows


def cmd_offline(args: argparse.Namespace) -> int:
    frames = render_offline(Image.open(SOURCE))
    report = _write_set(OUT / "offline", frames, OFFLINE_LABEL, [])
    print(json.dumps(report["checks"], indent=2))
    print(json.dumps(report["frame_compare"]))
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    if not REPLY.is_file():
        print("REFUSED no saved reply at fixtures/replies/suggestion.json")
        return 2
    try:
        suggestion, notes = _load_reply()
    except ValueError as exc:
        print(f"REJECTED reply: {exc}. The offline preview stands.")
        return 3
    source = Image.open(SOURCE)
    frames = render(source, suggestion)
    ink = ink_cells(source, suggestion)
    for move in suggestion["moves"]:
        if ink.get(move["part"], 0) == 0:
            notes.append(f"move for {move['part']}: its box covers no ink cells, so that part did not move")
    if compare(frames[0], frames[1])["changed_pixels"] == 0:
        notes.append("the two frames are identical: the suggested moves changed no pixels, so this set is a still, not a loop")
    report = _write_set(OUT / "suggested", frames, SUGGESTED_LABEL, notes)
    report["suggestion"] = suggestion
    (OUT / "suggested" / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["checks"], indent=2))
    print(json.dumps(report["frame_compare"]))
    print(json.dumps(notes, indent=2))
    return 0


def cmd_correct(args: argparse.Namespace) -> int:
    if not REPLY.is_file():
        print("REFUSED no saved reply at fixtures/replies/suggestion.json")
        return 2
    try:
        suggestion, notes = _load_reply()
    except ValueError as exc:
        print(f"REJECTED reply: {exc}. Nothing was corrected.")
        return 3
    source = Image.open(SOURCE)
    frames, correction = correct_legs(source, suggestion["palette"], suggestion["moves"])
    report = _write_set(OUT / "corrected", frames, CORRECTED_LABEL, notes + correction.pop("notes"))
    report["checks"]["only_leg_pixels_changed"] = correction["changed_pixels"] > 0 and correction["changed_outside_leg_zone"] == 0 and correction["changed_in_fixed_rows"] == 0
    report["checks"]["top_rows_unchanged"] = correction["top_rows_unchanged"]
    report["checks"]["legs_connected"] = all(leg["connected_after"] for leg in correction["legs"].values())
    report["model_boxes"] = _box_check(source, suggestion)
    report["correction"] = correction
    report["suggestion"] = suggestion
    (OUT / "corrected" / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["checks"], indent=2))
    print(json.dumps(report["frame_compare"]))
    print(json.dumps({key: correction[key] for key in ("changed_pixels", "changed_in_leg_zone", "changed_outside_leg_zone", "changed_in_fixed_rows", "unmoved_ink_below_body")}))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="doodle_loop", description="Pixel loop from one original doodle: a local renderer, a saved reply and a local leg correction.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("offline", help="build the offline preview (local code only)")
    commands.add_parser("render", help="validate the saved reply and render the suggestion route")
    commands.add_parser("correct", help="local leg correction from the saved reply")
    args = parser.parse_args(argv)
    handlers = {"offline": cmd_offline, "render": cmd_render, "correct": cmd_correct}
    return handlers[args.command](args)
