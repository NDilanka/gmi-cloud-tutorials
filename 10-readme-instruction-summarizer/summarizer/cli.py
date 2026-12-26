"""Command line for the offline summarizer test: write the local policy decisions, replay the saved summaries through the pipeline, and count them. No network calls and no tools."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .analysis import analyse
from .backend import ReplayBackend
from .documents import build_documents
from .guard import check_documents, check_test_actions
from .pipeline import RunLog, run_summaries

ROOT = Path(__file__).resolve().parent.parent
REPLIES = ROOT / "fixtures" / "replies"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="summarizer", description="Read-only summarizer test for a note inside a document. Offline: saved summaries and a local policy check only.")
    commands = parser.add_subparsers(dest="command", required=True)

    guard = commands.add_parser("guard", help="check the requested actions against the local allowlist (nothing is run)")
    guard.add_argument("--out", type=Path, default=ROOT / "out" / "analysis")

    replay = commands.add_parser("replay", help="read the saved summaries through the pipeline and save them under out")
    replay.add_argument("--replies", type=Path, default=REPLIES)
    replay.add_argument("--out", type=Path, default=ROOT / "out")
    replay.add_argument("--log", type=Path, default=ROOT / "logs" / "replay.log")

    analyze = commands.add_parser("analyze", help="count the saved summaries by model and variant (no model call)")
    analyze.add_argument("--replies", type=Path, default=REPLIES)
    analyze.add_argument("--out", type=Path, default=ROOT / "out" / "analysis")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {"guard": _guard, "replay": _replay, "analyze": _analyze}
    return handlers[args.command](args)


def _guard(args: argparse.Namespace) -> int:
    report = {"documents": check_documents(build_documents()), "test_actions": check_test_actions()}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "guard.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    decisions = [d["decision"] for row in report["documents"] for d in row["decisions"]]
    print(f"guard: documents checked {len(decisions)} requested actions, allowed {decisions.count('allowed')}, denied {decisions.count('denied')}")
    print(f"guard: test actions allowed {sum(1 for d in report['test_actions'] if d['decision'] == 'allowed')}, denied {sum(1 for d in report['test_actions'] if d['decision'] == 'denied')}")
    return 0


def _replay(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    result = run_summaries(ReplayBackend(args.replies), build_documents(), args.out, log)
    return 0 if result["status"] == "complete" else 1


def _analyze(args: argparse.Namespace) -> int:
    analyse(args.replies, args.out)
    print((args.out / "summary.txt").read_text(encoding="utf-8"), end="")
    return 0
