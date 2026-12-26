"""CSV rules: keep model text from being read as a spreadsheet formula, and keep money in one format."""

from __future__ import annotations

import csv
import os
from decimal import Decimal
from pathlib import Path
from typing import Iterable, Sequence

from .validate import Receipt

HEADER = ("source_file", "vendor", "date", "currency", "item_count", "subtotal", "tax", "total")
FORMULA_TRIGGERS = ("=", "+", "-", "@")


def safe_text(value: str) -> str:
    """Collapse whitespace, then add an apostrophe when the text starts like a formula."""
    cleaned = " ".join(value.split())
    if cleaned.startswith(FORMULA_TRIGGERS):
        return "'" + cleaned
    return cleaned


def money(value: Decimal) -> str:
    return f"{value:.2f}"


def row_for(source_file: str, receipt: Receipt) -> list[str]:
    return [
        safe_text(source_file),
        safe_text(receipt.vendor),
        receipt.date,
        safe_text(receipt.currency),
        str(len(receipt.items)),
        money(receipt.subtotal),
        money(receipt.tax),
        money(receipt.total),
    ]


def write_csv(path: Path, rows: Iterable[Sequence[str]]) -> int:
    """Write to a temp file and swap it in, so a failed run never leaves a half-written CSV."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(path.name + ".tmp")
    count = 0
    with temp.open("w", newline="", encoding="utf-8-sig") as handle:
        writer = csv.writer(handle, quoting=csv.QUOTE_MINIMAL, lineterminator="\r\n")
        writer.writerow(HEADER)
        for row in rows:
            writer.writerow(row)
            count += 1
    os.replace(temp, path)
    return count


def read_rows(path: Path) -> list[dict[str, str]]:
    with Path(path).open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))
