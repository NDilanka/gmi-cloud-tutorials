"""Offline re-score of the saved live replies. It makes no model call: each saved reply is read as data, checked with the chosen text rule, and run through the same test files and harness as the live run."""

from __future__ import annotations

import json
from pathlib import Path

from .cases import DEFAULT_TEXT_RULE, MIN_ACCEPTED, TEXT_RULES, ReplyRefused, _checked_rule, parse_reply, validate_cases
from .fixtures_spec import FUNCTIONS
from .runner import format_report, run_all
from .tests_gen import write_test_files


def rescore(replies_dir: Path, out_dir: Path, rule: str = DEFAULT_TEXT_RULE) -> dict:
    _checked_rule(rule)
    replies_dir, out_dir = Path(replies_dir), Path(out_dir)
    accepted_by_name: dict[str, list[dict]] = {}
    counts: dict[str, dict] = {}
    lines = []
    for name in FUNCTIONS:
        reply = (replies_dir / f"{name}.txt").read_text(encoding="utf-8")
        try:
            raw_cases = parse_reply(reply)
        except ReplyRefused as exc:
            raise ValueError(f"saved reply for {name} is refused ({exc.code}): {exc.detail}") from None
        accepted, rejected = validate_cases(name, raw_cases, rule)
        if len(accepted) < MIN_ACCEPTED:
            raise ValueError(f"only {len(accepted)} usable cases for {name}")
        accepted_by_name[name] = accepted
        counts[name] = {"generated": len(raw_cases), "accepted": len(accepted), "rejected": len(rejected)}
        (out_dir / "cases").mkdir(parents=True, exist_ok=True)
        (out_dir / "cases" / f"{name}.json").write_text(
            json.dumps({"function": name, "rule": rule, "accepted": accepted, "rejected": rejected}, indent=2) + "\n",
            encoding="utf-8",
        )
        lines.append(f"{name}: generated {len(raw_cases)}, accepted {len(accepted)}, text rule {rule}")
        lines.extend(f"  rejected case {case['index']}: {case['reason']}" for case in rejected)
    write_test_files(accepted_by_name, out_dir / "tests")
    report = run_all(out_dir / "tests")
    report["rule"] = rule
    report["cases"] = counts
    (out_dir / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    (out_dir / "rescore.log").write_text("\n".join(lines + [format_report(report)]) + "\n", encoding="utf-8")
    return report
