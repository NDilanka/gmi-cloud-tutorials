"""Command line for the offline self-preference test: check saved answers for self-identifying phrases, replay the saved answers and judgments, and count the four categories. No network calls."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .analysis import summarise, table
from .backend import MODELS, ReplayBackend
from .blinding import blinding_report
from .fixtures import QUESTIONS_PATH, load_questions
from .pipeline import RunLog, run_study

ROOT = Path(__file__).resolve().parent.parent
REPLIES = ROOT / "fixtures" / "replies"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="self_judges", description="Tests whether two answerers judge their own answers more kindly, in both orders. Offline: saved replies only.")
    commands = parser.add_subparsers(dest="command", required=True)

    blind = commands.add_parser("blinding", help="check saved answers for self-identifying phrases (no model call)")
    blind.add_argument("--answers", type=Path, default=REPLIES / "answers")
    blind.add_argument("--questions", type=Path, default=QUESTIONS_PATH)
    blind.add_argument("--out", type=Path, default=ROOT / "out" / "blinding.json")

    replay = commands.add_parser("replay", help="read the saved answers and judgments, run the blinding check, and write the judgments")
    replay.add_argument("--questions", type=Path, default=QUESTIONS_PATH)
    replay.add_argument("--replies", type=Path, default=REPLIES)
    replay.add_argument("--out", type=Path, default=ROOT / "out")
    replay.add_argument("--log", type=Path, default=ROOT / "logs" / "replay.log")

    analyze = commands.add_parser("analyze", help="count the four categories for each judge (no model call)")
    analyze.add_argument("--judgments", type=Path, default=ROOT / "out" / "judgments.json")
    analyze.add_argument("--out", type=Path, default=ROOT / "out" / "counts.json")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {"blinding": _blinding, "replay": _replay, "analyze": _analyze}
    return handlers[args.command](args)


def _blinding(args: argparse.Namespace) -> int:
    questions = load_questions(args.questions)
    answers = {}
    for key in MODELS:
        for question in questions:
            path = args.answers / key / f"{question['id']}.txt"
            if not path.is_file():
                print(f"missing answer file: {path}")
                return 2
            answers[(key, question["id"])] = path.read_text(encoding="utf-8").strip()
    report = blinding_report(questions, answers, list(MODELS))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"blinding: checked {len(questions)} questions, left out {report['excluded'] or 'none'}")
    return 0


def _replay(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    questions = load_questions(args.questions)
    result = run_study(questions, ReplayBackend(args.replies), args.out, log)
    if result["status"] != "complete":
        return 1
    report = summarise(result["rows"], result["judged"], list(MODELS))
    (args.out / "counts.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(table(report))
    return 0


def _analyze(args: argparse.Namespace) -> int:
    data = json.loads(args.judgments.read_text(encoding="utf-8"))
    if data.get("status") != "complete":
        print("not analyzed: the run did not complete")
        return 2
    report = summarise(data["rows"], data["questions"], list(MODELS))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(table(report))
    return 0
