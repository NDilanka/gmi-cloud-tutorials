"""Command line for the offline planted-bug check: run the hand-written golden cases, replay the saved replies through the same checks, and re-score them with a text rule. No network calls."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .backend import ReplayBackend
from .cases import DEFAULT_TEXT_RULE, TEXT_RULES, validate_cases
from .fixtures_spec import FUNCTIONS
from .pipeline import RunLog, run_generation
from .rescore import rescore as rescore_replies
from .runner import format_report, run_all
from .tests_gen import write_test_files

ROOT = Path(__file__).resolve().parent.parent
GOLDEN = ROOT / "fixtures" / "golden_cases.json"
REPLIES = ROOT / "fixtures" / "replies"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="plant_check", description="Checks whether tests written from a spec catch planted logic bugs. Offline: golden cases and saved replies only.")
    commands = parser.add_subparsers(dest="command", required=True)

    golden = commands.add_parser("golden", help="run the tests on the hand-written golden cases")
    golden.add_argument("--out", type=Path, default=ROOT / "out" / "golden")

    replay = commands.add_parser("replay", help="read the saved replies, check each case, write the tests, and run them")
    replay.add_argument("--replies", type=Path, default=REPLIES)
    replay.add_argument("--out", type=Path, default=ROOT / "out")
    replay.add_argument("--log", type=Path, default=ROOT / "logs" / "replay.log")

    rescore = commands.add_parser("rescore", help="re-score the saved replies with a text rule")
    rescore.add_argument("--replies", type=Path, default=REPLIES)
    rescore.add_argument("--rule", choices=sorted(TEXT_RULES), default=DEFAULT_TEXT_RULE)
    rescore.add_argument("--out", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {"golden": _golden, "replay": _replay, "rescore": _rescore}
    return handlers[args.command](args)


def _golden(args: argparse.Namespace) -> int:
    raw = json.loads(GOLDEN.read_text(encoding="utf-8"))
    accepted = {}
    for name in FUNCTIONS:
        ok, rejected = validate_cases(name, raw[name])
        if rejected:
            print(f"golden cases for {name} were rejected: {rejected}")
            return 2
        accepted[name] = ok
    return _judge(accepted, args.out, RunLog(None, echo=False))


def _replay(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    result = run_generation(ReplayBackend(args.replies), args.out, log)
    if result["status"] != "complete":
        log.write("NOT COMPLETE: no tests were run and no results were written")
        return 1
    return _judge(result["accepted"], args.out, log)


def _judge(accepted_by_name: dict, out_dir: Path, log: RunLog) -> int:
    write_test_files(accepted_by_name, Path(out_dir) / "tests")
    report = run_all(Path(out_dir) / "tests")
    (Path(out_dir) / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    log.write("RESULTS written to results.json")
    print(format_report(report))
    return 0


def _rescore(args: argparse.Namespace) -> int:
    try:
        report = rescore_replies(args.replies, args.out, args.rule)
    except ValueError as exc:
        print(f"not scored: {exc}")
        return 2
    print(format_report(report))
    return 0
