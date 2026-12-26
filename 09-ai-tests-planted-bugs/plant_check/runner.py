"""Runs each generated test file on the clean reference first, then on each planted mutant. A mutant counts as killed only when the reference passes the same file, so a file that fails everything is never counted as a catch."""

from __future__ import annotations

import json
from pathlib import Path

from .harness import run_candidate

ROOT = Path(__file__).resolve().parent.parent
CANDIDATES = ROOT / "candidates"
FUNCTIONS = ("slugify", "merge_intervals", "roman_numerals")
MUTANTS = ("m1", "m2", "m3")


def planted_notes() -> dict:
    return json.loads((CANDIDATES / "planted.json").read_text(encoding="utf-8"))


def run_function(name: str, test_file: Path) -> dict:
    notes = planted_notes()[name]
    reference = run_candidate(name, CANDIDATES / name / "ref.py", test_file)
    reference_ok = reference["exit"] == 0 and reference["failed"] == 0 and reference["passed"] > 0
    mutants = {}
    for label in MUTANTS:
        result = run_candidate(name, CANDIDATES / name / f"{label}.py", test_file)
        caught = result["failed"] > 0
        mutants[label] = {
            "bug": notes[label]["bug"],
            "caught_by_file": caught,
            "valid_kill": caught and reference_ok,
            "passed": result["passed"],
            "failed": result["failed"],
            "failures": result["failures"],
            "exit": result["exit"],
            "error": result["error"],
        }
    return {"function": name, "reference": reference, "reference_ok": reference_ok, "mutants": mutants}


def summarise(functions: list[dict]) -> dict:
    total = len(functions) * len(MUTANTS)
    return {
        "functions": len(functions),
        "reference_passed": sum(1 for f in functions if f["reference_ok"]),
        "mutants": total,
        "valid_kills": sum(1 for f in functions for m in f["mutants"].values() if m["valid_kill"]),
        "survivors": [
            {"function": f["function"], "mutant": label, "bug": m["bug"]}
            for f in functions if f["reference_ok"]
            for label, m in f["mutants"].items() if not m["valid_kill"]
        ],
        "false_failures": [
            {"function": f["function"], "failures": f["reference"]["failures"], "error": f["reference"]["error"]}
            for f in functions if not f["reference_ok"]
        ],
    }


def run_all(test_dir: Path) -> dict:
    functions = [run_function(name, Path(test_dir) / f"test_{name}.py") for name in FUNCTIONS]
    return {"functions": functions, "summary": summarise(functions)}


def format_report(report: dict) -> str:
    lines = [f"{'function':<17}{'reference':<14}{'m1':<12}{'m2':<12}{'m3':<12}"]
    for entry in report["functions"]:
        reference = "passes" if entry["reference_ok"] else f"FAILS ({entry['reference']['failed']})"
        cells = []
        for label in MUTANTS:
            mutant = entry["mutants"][label]
            if not entry["reference_ok"]:
                cells.append("not counted")
            else:
                cells.append("killed" if mutant["valid_kill"] else "survived")
        lines.append(f"{entry['function']:<17}{reference:<14}{cells[0]:<12}{cells[1]:<12}{cells[2]:<12}")
    s = report["summary"]
    lines.append(f"reference passed {s['reference_passed']} of {s['functions']}; valid kills {s['valid_kills']} of {s['mutants']}")
    return "\n".join(lines)
