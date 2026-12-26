"""Command line for the thumbnail revision check, offline: draw the pairs, run the pixel diff, score saved replies.

The model step is not run here. prompt.py shows its request text. fixtures/replies holds synthetic replies written for the
planted answer key, so the scoring can be run and read without a model call.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from PIL import Image

from .diff import annotate, changed_boxes, largest_difference, threshold_from_resave
from .pairs import write_pairs
from .score import kept_flags, parse_flags, score_run

ROOT = Path(__file__).resolve().parent.parent
PAIRS_DIR = ROOT / "inputs" / "pairs"
REPLIES_DIR = ROOT / "fixtures" / "replies"
DIFF_DIR = ROOT / "out" / "diff"
REPLAY_DIR = ROOT / "out" / "replay"


def load_manifest(pairs_dir: Path = PAIRS_DIR) -> list[dict]:
    return json.loads((pairs_dir / "manifest.json").read_text(encoding="utf-8"))


def noise_threshold(pairs_dir: Path = PAIRS_DIR) -> int:
    control = next(p for p in load_manifest(pairs_dir) if p["change"] == "resaved_png")
    return threshold_from_resave(Image.open(pairs_dir / control["before"]), Image.open(pairs_dir / control["after"]))


def diff_pair(pair: dict, limit: int, pairs_dir: Path = PAIRS_DIR) -> dict:
    before = Image.open(pairs_dir / pair["before"]).convert("RGB")
    after = Image.open(pairs_dir / pair["after"]).convert("RGB")
    return {
        "pair_id": pair["id"],
        "kind": pair["kind"],
        "change": pair["change"],
        "expected_type": pair["expected_type"],
        "threshold": limit,
        "largest_difference": largest_difference(before, after),
        "changed_boxes": changed_boxes(before, after, limit),
    }


def replay(out_dir: Path = REPLAY_DIR, replies_dir: Path = REPLIES_DIR, pairs_dir: Path = PAIRS_DIR) -> list[dict]:
    """Reads each pair's saved reply, keeps the flags that overlap a changed box, and writes one record per pair."""
    limit = noise_threshold(pairs_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    records = []
    for pair in load_manifest(pairs_dir):
        boxes = diff_pair(pair, limit, pairs_dir)["changed_boxes"]
        record = {
            "pair_id": pair["id"],
            "kind": pair["kind"],
            "change": pair["change"],
            "expected_type": pair["expected_type"],
            "changed_boxes": boxes,
        }
        reply_path = replies_dir / f"{pair['id']}.json"
        if not reply_path.is_file():
            record.update({"parse_error": "no saved reply", "flags_returned": None, "kept": [], "dropped": None})
        else:
            try:
                flags = parse_flags(reply_path.read_text(encoding="utf-8"))
                kept, dropped = kept_flags(flags, boxes)
                record.update({"parse_error": None, "flags_returned": len(flags), "kept": kept, "dropped": dropped})
            except ValueError as exc:
                record.update({"parse_error": str(exc), "flags_returned": None, "kept": [], "dropped": None})
        (out_dir / f"{pair['id']}.flags.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        records.append(record)
    return records


def score(out_dir: Path = REPLAY_DIR, pairs_dir: Path = PAIRS_DIR) -> dict:
    results, missing = [], []
    for pair in load_manifest(pairs_dir):
        path = out_dir / f"{pair['id']}.flags.json"
        if not path.is_file():
            missing.append(pair["id"])
            continue
        record = json.loads(path.read_text(encoding="utf-8"))
        results.append({"pair_id": pair["id"], "kind": pair["kind"], "expected_type": pair["expected_type"], "kept": record["kept"]})
    summary = score_run(results)
    summary["pairs_without_reply"] = missing
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "score.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def cmd_pairs(args: argparse.Namespace) -> int:
    for pair in write_pairs(PAIRS_DIR):
        print(f"{pair['id']} {pair['kind']} {pair['change']} expected={pair['expected_type']}")
    return 0


def cmd_diff(args: argparse.Namespace) -> int:
    limit = noise_threshold()
    DIFF_DIR.mkdir(parents=True, exist_ok=True)
    for pair in load_manifest():
        record = diff_pair(pair, limit)
        (DIFF_DIR / f"{pair['id']}.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        after = Image.open(PAIRS_DIR / pair["after"]).convert("RGB")
        annotate(after, record["changed_boxes"], DIFF_DIR / f"{pair['id']}_annotated.png")
        print(f"{pair['id']} threshold={limit} largest={record['largest_difference']} boxes={len(record['changed_boxes'])} {record['changed_boxes']}")
    return 0


def cmd_replay(args: argparse.Namespace) -> int:
    for record in replay():
        print(
            f"{record['pair_id']} flags_returned={record['flags_returned']} kept={len(record['kept'])} "
            f"dropped={record['dropped']} parse_error={record['parse_error']}"
        )
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    print(json.dumps(score(), indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="thumb_check", description="Check a thumbnail revision for planted problems, with a pixel diff and scored replies.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("pairs", help="draw the five synthetic pairs into inputs/pairs")
    commands.add_parser("diff", help="threshold, changed boxes and annotated PNG for each pair")
    commands.add_parser("replay", help="keep the saved replies' flags that overlap a changed box")
    commands.add_parser("score", help="score the replayed flags against the planted problems")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {"pairs": cmd_pairs, "diff": cmd_diff, "replay": cmd_replay, "score": cmd_score}
    return handlers[args.command](args)
