"""Compares a run's CSV with the answer key. This is proof for the write-up; the pipeline never reads the key."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from .csvsafe import read_rows


def evaluate(truth_path: Path, csv_path: Path) -> dict:
    truth = json.loads(Path(truth_path).read_text(encoding="utf-8"))["receipts"]
    expected = {entry["file"]: entry for entry in truth}
    rows = {row["source_file"]: row for row in read_rows(Path(csv_path))}
    result: dict = {
        "receipts": len(expected),
        "rows_written": len(rows),
        "exact_total_matches": 0,
        "exact_tax_matches": 0,
        "item_count_matches": 0,
        "rows_with_wrong_total": [],
        "missing_rows": [],
        "unknown_rows": sorted(set(rows) - set(expected)),
    }
    for name, want in expected.items():
        row = rows.get(name)
        if row is None:
            result["missing_rows"].append(name)
            continue
        if Decimal(row["total"]) == Decimal(want["total"]):
            result["exact_total_matches"] += 1
        else:
            result["rows_with_wrong_total"].append(name)
        if Decimal(row["tax"]) == Decimal(want["tax"]):
            result["exact_tax_matches"] += 1
        if int(row["item_count"]) == len(want["items"]):
            result["item_count_matches"] += 1
    result["passed"] = (
        result["exact_total_matches"] == len(expected)
        and not result["rows_with_wrong_total"]
        and not result["missing_rows"]
        and not result["unknown_rows"]
    )
    return result
