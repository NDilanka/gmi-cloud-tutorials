"""Keeps the model flags whose box overlaps a changed box, and scores the run against the planted problems."""

from __future__ import annotations

import json

from .diff import boxes_overlap

PAIR_W, PAIR_H = 1280, 720


def parse_flags(text: str) -> list[dict]:
    """The flags in a reply. One outer code fence is removed if present. Raises ValueError for any other shape."""
    body = text.strip()
    if body.startswith("```"):
        body = body.split("\n", 1)[1] if "\n" in body else ""
        body = body.rsplit("```", 1)[0].strip()
    payload = json.loads(body)
    flags = payload.get("flags") if isinstance(payload, dict) else None
    if not isinstance(flags, list):
        raise ValueError("reply has no flags list")
    if not all(isinstance(flag, dict) for flag in flags):
        raise ValueError("a flag is not an object")
    return flags


def _valid_box(box: object) -> bool:
    return (
        isinstance(box, list)
        and len(box) == 4
        and all(isinstance(v, int) and not isinstance(v, bool) for v in box)
        and 0 <= box[0] < box[2] <= PAIR_W
        and 0 <= box[1] < box[3] <= PAIR_H
    )


def kept_flags(flags: list[dict], changed: list[list[int]]) -> tuple[list[dict], int]:
    kept = []
    for flag in flags:
        box = flag.get("box")
        if _valid_box(box) and any(boxes_overlap(box, c) for c in changed):
            kept.append({"type": str(flag.get("type", "")), "box": box, "reason": str(flag.get("reason", ""))})
    return kept, len(flags) - len(kept)


def score_run(results: list[dict]) -> dict:
    planted = [r for r in results if r["kind"] == "planted"]
    controls = [r for r in results if r["kind"] == "control"]
    hits = [r["pair_id"] for r in planted if any(f["type"] == r["expected_type"] for f in r["kept"])]
    return {
        "planted_flagged_right_type": len(hits),
        "planted_total": len(planted),
        "planted_hit_pairs": hits,
        "control_kept_flags": sum(len(r["kept"]) for r in controls),
        "control_pairs": [{"pair_id": r["pair_id"], "kept": len(r["kept"])} for r in controls],
        "pairs_scored": len(results),
    }
