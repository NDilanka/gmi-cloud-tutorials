"""Command line for the offline docs link doctor: check a folder, replay the saved replies, show the diff, apply it to a disposable copy, and score the picks against the answer key. No network calls."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .backend import ReplayBackend
from .checker import broken_links
from .fixer import RefusedTarget, apply_picks, propose
from .pipeline import RunLog, run_links
from .score import score

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "fixtures" / "docs"
REPLIES = ROOT / "fixtures" / "replies"
KEY = ROOT / "fixtures" / "answer_key.json"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="docs_doctor", description="Repairs broken Markdown links from a folder's own files, diff first, scored against an answer key. Offline: saved replies only.")
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser("check", help="list the broken links and their candidates")
    check.add_argument("--docs", type=Path, default=DOCS)
    check.add_argument("--out", type=Path, default=None)

    replay = commands.add_parser("replay", help="read the saved reply for each broken link, check it, and write the picks and the diff")
    replay.add_argument("--docs", type=Path, default=DOCS)
    replay.add_argument("--replies", type=Path, default=REPLIES)
    replay.add_argument("--out", type=Path, default=ROOT / "out")
    replay.add_argument("--log", type=Path, default=ROOT / "logs" / "replay.log")

    fix = commands.add_parser("fix", help="show the diff for the picks; --apply writes a disposable copy only")
    fix.add_argument("--picks", type=Path, required=True)
    fix.add_argument("--docs", type=Path, default=DOCS)
    fix.add_argument("--out", type=Path, default=ROOT / "out")
    fix.add_argument("--apply", action="store_true")
    fix.add_argument("--target", type=Path, default=None, help="a folder under out/disposable")

    compare = commands.add_parser("score", help="score the picks against the answer key and rescan the disposable copy")
    compare.add_argument("--picks", type=Path, default=ROOT / "out" / "picks.json")
    compare.add_argument("--docs", type=Path, default=DOCS)
    compare.add_argument("--target", type=Path, default=ROOT / "out" / "disposable" / "docs")
    compare.add_argument("--key", type=Path, default=KEY)
    compare.add_argument("--out-json", type=Path, default=ROOT / "out" / "score.json")
    compare.add_argument("--log", type=Path, default=ROOT / "logs" / "score.log")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    handlers = {"check": _check, "replay": _replay, "fix": _fix, "score": _score}
    return handlers[args.command](args)


def _check(args: argparse.Namespace) -> int:
    items = broken_links(args.docs)
    report = {"broken": len(items), "links": [b.as_dict() for b in items]}
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for b in items:
        names = ", ".join(path for path, _ in b.candidates) or "(none)"
        print(f"{b.item} -> {b.resolved} missing; candidates: {names}")
    print(f"broken links: {len(items)}")
    return 0


def _replay(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    items = broken_links(args.docs)
    if not items:
        log.write("NOTHING the folder has no broken links")
        return 0
    outcomes = run_links(items, ReplayBackend(args.replies), args.out, log)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "picks.json").write_text(json.dumps([o.as_dict() for o in outcomes], indent=2) + "\n", encoding="utf-8")
    accepted = [o.as_dict() for o in outcomes if o.status == "accepted"]
    (args.out / "proposed.patch").write_text(propose(args.docs, accepted), encoding="utf-8")
    log.write(f"PROPOSED diff written for {len(accepted)} accepted picks; nothing is applied")
    return 0 if all(o.status == "accepted" for o in outcomes) else 1


def _fix(args: argparse.Namespace) -> int:
    picks = json.loads(args.picks.read_text(encoding="utf-8"))
    accepted = [p for p in picks if p["status"] == "accepted"]
    if not args.apply:
        patch = propose(args.docs, accepted)
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "proposed.patch").write_text(patch, encoding="utf-8")
        print(patch or "no changes proposed")
        print("dry run: nothing was written. Add --apply --target out\\disposable\\docs to write a disposable copy.")
        return 0
    if args.target is None:
        print("not applied: --apply needs --target under out/disposable")
        return 2
    try:
        result = apply_picks(args.docs, args.target, accepted)
    except RefusedTarget as exc:
        print(f"not applied: {exc}")
        return 2
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "applied.patch").write_text(result["patch"], encoding="utf-8")
    applied = {k: v for k, v in result.items() if k != "patch"}
    (args.out / "applied.json").write_text(json.dumps(applied, indent=2) + "\n", encoding="utf-8")
    print(f"applied {len(result['changed_files'])} files to a disposable copy; broken links after rescan: {len(result['broken_after'])}")
    return 0


def _score(args: argparse.Namespace) -> int:
    log = RunLog(args.log)
    if not args.target.is_dir():
        print("no disposable copy to rescan: run fix --apply first")
        return 2
    picks = json.loads(args.picks.read_text(encoding="utf-8"))
    key = json.loads(args.key.read_text(encoding="utf-8"))
    before = len(broken_links(args.docs))
    after = [b.as_dict() for b in broken_links(args.target)]
    report = score(key, picks, before, after)
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for row in report["rows"]:
        log.write(f"SCORE {row['item']} pick={row['pick'] or '-'} expected={row['expected']} {row['verdict']}")
    log.write(
        f"TOTAL correct fixes {report['correct_fix']} of {report['fixable']}; correct abstentions {report['correct_abstention']}; "
        f"wrong picks {report['wrong_pick']}; abstained {report['abstained']}; "
        f"broken links before {report['broken_before']} and after rescan {report['broken_after']}"
    )
    return 0
