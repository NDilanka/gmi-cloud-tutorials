"""Command line for the receipt demo: turn saved replies into CSV rows, check the CSV against the answer key, or show rejected replies."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .backends import ReplayBackend
from .evaluate import evaluate
from .pipeline import IMAGE_SUFFIXES, RunLog, image_sources, run_batch

ROOT = Path(__file__).resolve().parent.parent
REPLY_SUFFIXES = (".json", ".txt")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="receipt_csv",
        description="Turn receipt photos into CSV rows. A row is written only if the reply passes the checks.",
    )
    commands = parser.add_subparsers(dest="command", required=True)

    run = commands.add_parser("run", help="turn receipt images into CSV rows, using saved replies")
    run.add_argument("--input", type=Path, default=ROOT / "fixtures" / "receipts", help="folder of receipt images")
    run.add_argument("--replies", type=Path, default=ROOT / "fixtures" / "replies", help="folder of saved replies, one per image")
    run.add_argument("--out", type=Path, default=ROOT / "out" / "receipts.csv")
    run.add_argument("--log", type=Path, default=ROOT / "logs" / "run.log")

    check = commands.add_parser("check", help="compare a CSV with the answer key (proof only)")
    check.add_argument("--truth", type=Path, default=ROOT / "fixtures" / "truth.json")
    check.add_argument("--csv", type=Path, default=ROOT / "out" / "receipts.csv")
    check.add_argument("--log", type=Path, default=ROOT / "logs" / "check.log")

    reject = commands.add_parser("reject-demo", help="run saved bad replies through the same checks")
    reject.add_argument("--dir", type=Path, default=ROOT / "fixtures" / "bad_replies")
    reject.add_argument("--out", type=Path, default=ROOT / "out" / "bad_pass.csv")
    reject.add_argument("--log", type=Path, default=ROOT / "logs" / "reject-demo.log")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "run":
        return _run(args)
    if args.command == "check":
        return _check(args)
    return _reject_demo(args)


def _run(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    if not args.input.is_dir():
        log.write(f"REFUSED input folder not found: {args.input}")
        return 2
    images = sorted(p for p in args.input.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)
    if not images:
        log.write(f"REFUSED no receipt images in {args.input}")
        return 2
    backend = ReplayBackend(args.replies)
    run_batch(f"backend={backend.name}", image_sources(images, backend), args.out, log)
    return 0


def _check(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    result = evaluate(args.truth, args.csv)
    log.write("CHECK " + json.dumps(result, sort_keys=True))
    return 0 if result["passed"] else 1


def _reject_demo(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    files = sorted(p for p in args.dir.iterdir() if p.suffix.lower() in REPLY_SUFFIXES)
    sources = [(p.name, lambda path=p: path.read_text(encoding="utf-8")) for p in files]
    run_batch("reject-demo", sources, args.out, log)
    return 0
