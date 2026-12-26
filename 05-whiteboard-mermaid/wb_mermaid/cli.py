"""Command line for the whiteboard tutorial, offline: check the saved replies and score them against the answer key.

The live model step is not included. prompt.py shows its request text. fixtures/replies holds synthetic replies written by
hand from the answer key, so the check and the score can be run and read without a model call.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import mermaid
from .backend import ReplayBackend
from .compare import score
from .pipeline import RunLog, run_sketches

ROOT = Path(__file__).resolve().parent.parent


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="wb_mermaid", description="Whiteboard sketches to Mermaid flowcharts, checked and scored against an answer key. Offline: saved replies only.")
    commands = parser.add_subparsers(dest="command", required=True)

    replay = commands.add_parser("replay", help="check each saved reply and save the Mermaid that passes")
    replay.add_argument("--input", type=Path, default=ROOT / "fixtures" / "sketches")
    replay.add_argument("--replies", type=Path, default=ROOT / "fixtures" / "replies")
    replay.add_argument("--out", type=Path, default=ROOT / "out")
    replay.add_argument("--log", type=Path, default=ROOT / "logs" / "replay.log")

    compare = commands.add_parser("score", help="compare saved Mermaid replies with the answer key")
    compare.add_argument("--truth", type=Path, default=ROOT / "fixtures" / "truth.json")
    compare.add_argument("--replies", type=Path, default=ROOT / "out" / "replies")
    compare.add_argument("--out-json", type=Path, default=ROOT / "out" / "score.json")
    compare.add_argument("--log", type=Path, default=ROOT / "logs" / "score.log")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "replay":
        return _replay(args)
    return _score(args)


def _replay(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    images = sorted(args.input.glob("*.png")) if args.input.is_dir() else []
    if not images:
        log.write(f"REFUSED no sketches in {args.input}")
        return 2
    outcomes = run_sketches(images, ReplayBackend(args.replies), args.out, log)
    return 0 if all(o.status == "accepted" for o in outcomes) else 1


def _score(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    truth = json.loads(args.truth.read_text(encoding="utf-8"))
    results = []
    totals = {"nodes_truth": 0, "nodes_found": 0, "nodes_matched": 0, "edges_truth": 0, "edges_found": 0, "edges_matched": 0}
    for sketch in truth["sketches"]:
        totals["nodes_truth"] += len(sketch["nodes"])
        totals["edges_truth"] += len(sketch["edges"])
        reply_path = args.replies / f"{sketch['id']}.txt"
        if not reply_path.is_file():
            entry = {"sketch": sketch["id"], "status": "no_reply"}
        else:
            try:
                diagram = mermaid.check(reply_path.read_text(encoding="utf-8"))
            except mermaid.MermaidError as exc:
                entry = {"sketch": sketch["id"], "status": "rejected", "code": exc.code, "detail": exc.detail}
            else:
                result = score(sketch, diagram)
                entry = {"sketch": sketch["id"], "status": "scored", **result}
                totals["nodes_found"] += result["nodes"]["found"]
                totals["nodes_matched"] += result["nodes"]["matched"]
                totals["edges_found"] += result["edges"]["found"]
                totals["edges_matched"] += result["edges"]["matched"]
        results.append(entry)
        log.write(_describe_score(entry))
    report = {
        "results": results,
        "totals": totals,
        "nodes": {
            "precision": _ratio(totals["nodes_matched"], totals["nodes_found"]),
            "recall": _ratio(totals["nodes_matched"], totals["nodes_truth"]),
        },
        "edges": {
            "precision": _ratio(totals["edges_matched"], totals["edges_found"]),
            "recall": _ratio(totals["edges_matched"], totals["edges_truth"]),
        },
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    log.write(f"TOTAL nodes matched {totals['nodes_matched']} of {totals['nodes_found']} found, {totals['nodes_truth']} in the answer key")
    log.write(f"TOTAL arrows matched {totals['edges_matched']} of {totals['edges_found']} found, {totals['edges_truth']} in the answer key")
    return 0


def _ratio(part: int, whole: int) -> float | None:
    return round(part / whole, 3) if whole else None


def _describe_score(entry: dict) -> str:
    if entry["status"] != "scored":
        return f"SCORE {entry['sketch']} {entry['status']} {entry.get('code', '')} {entry.get('detail', '')}".rstrip()
    n, e = entry["nodes"], entry["edges"]
    return (
        f"SCORE {entry['sketch']} nodes matched {n['matched']} of {n['found']} found, {n['truth']} in key; "
        f"arrows matched {e['matched']} of {e['found']} found, {e['truth']} in key, reversed {len(e['reversed'])}, "
        f"text right {e['label_right']} of {e['label_checked']}"
    )
