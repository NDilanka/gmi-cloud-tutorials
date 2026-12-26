"""Command line for the inbox triage tutorial, offline: check the board and the answer key, replay the saved replies, and score the labels.

The live model step is not included. triage.py holds the instructions the series sent. fixtures/replies holds synthetic
replies written by hand, so the reply check, the draft flags and the score can be run and read without a model call.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .backend import ReplayBackend
from .pipeline import RunLog, run_messages
from .score import score
from .triage import LABELS, load_board, load_key

ROOT = Path(__file__).resolve().parent.parent
BOARD = ROOT / "fixtures" / "board.json"
KEY = ROOT / "fixtures" / "answer_key.json"
REPLIES = ROOT / "fixtures" / "replies"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="inbox_triage", description="Sorts a synthetic creator inbox, checks each reply, and scores the labels against an answer key. Offline: saved replies only.")
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="check the board and the answer key")
    check.add_argument("--board", type=Path, default=BOARD)
    check.add_argument("--key", type=Path, default=KEY)

    replay = commands.add_parser("replay", help="check each saved reply, and write the labels and drafts")
    replay.add_argument("--board", type=Path, default=BOARD)
    replay.add_argument("--replies", type=Path, default=REPLIES)
    replay.add_argument("--out", type=Path, default=ROOT / "out")
    replay.add_argument("--log", type=Path, default=ROOT / "logs" / "replay.log")

    compare = commands.add_parser("score", help="compare the saved labels with the answer key")
    compare.add_argument("--key", type=Path, default=KEY)
    compare.add_argument("--labels", type=Path, default=ROOT / "out" / "labels.json")
    compare.add_argument("--out-json", type=Path, default=ROOT / "out" / "score.json")
    compare.add_argument("--log", type=Path, default=ROOT / "logs" / "score.log")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "check":
        return _check(args)
    if args.command == "replay":
        return _replay(args)
    return _score(args)


def _check(args: argparse.Namespace) -> int:
    try:
        messages = load_board(args.board)
        key = load_key(args.key, [m["id"] for m in messages])
    except ValueError as exc:
        print(f"not valid: {exc}")
        return 2
    counts = {label: sum(1 for v in key.values() if v == label) for label in LABELS}
    print(json.dumps({"messages": len(messages), "answer_key": counts}, sort_keys=True))
    return 0


def _replay(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    try:
        messages = load_board(args.board)
    except ValueError as exc:
        log.write(f"REFUSED {exc}")
        return 2
    outcomes = run_messages(messages, ReplayBackend(args.replies), args.out, log)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "labels.json").write_text(json.dumps([o.as_dict() for o in outcomes], indent=2) + "\n", encoding="utf-8")
    return 0 if all(o.status == "accepted" for o in outcomes) else 1


def _score(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    labels = json.loads(args.labels.read_text(encoding="utf-8"))
    key = load_key(args.key, [item["message"] for item in labels])
    report = score(key, labels)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for row in report["rows"]:
        log.write(_describe_row(row))
    log.write(
        f"TOTAL labels matched {report['matched']} of {report['of']}; "
        f"drafts flagged {report['drafts_flagged']} of {report['drafts_checked']} checked"
    )
    return 0


def _describe_row(row: dict) -> str:
    if row["status"] != "accepted":
        return f"SCORE {row['message']} {row['status']} {row['code']}".rstrip()
    flags = ", ".join(row["flags"]) if row["flags"] else "none"
    verdict = "match" if row["match"] else "MISS"
    return f"SCORE {row['message']} label {row['label']} key {row['truth']} {verdict} draft flags {flags}"
