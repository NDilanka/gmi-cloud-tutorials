"""Command line for the portfolio demo: build the offline reference page for one set, then check it. No model calls."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .checks import full_report
from .reference import render
from .sets import get_set


def cmd_build(args: argparse.Namespace) -> int:
    portfolio_set = get_set(args.set)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(render(portfolio_set), encoding="utf-8")
    print(f"wrote {args.out.name}")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    report = full_report(args.html, get_set(args.set), shots_dir=args.shots)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"set": report["set"], "passed": report["passed"], "first_failure": report["first_failure"]}))
    return 0 if report["passed"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="portfolio_gen", description="Build and check a creator portfolio page from five project lines.")
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="write the offline reference page for one set (code-built, not model output)")
    build.add_argument("--set", required=True)
    build.add_argument("--out", type=Path, required=True)
    check = commands.add_parser("check", help="static and browser checks on one page")
    check.add_argument("--set", required=True)
    check.add_argument("--html", type=Path, required=True)
    check.add_argument("--shots", type=Path)
    check.add_argument("--report", type=Path, required=True)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {"build": cmd_build, "check": cmd_check}
    return handlers[args.command](args)
