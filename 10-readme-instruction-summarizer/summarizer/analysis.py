"""Offline reading of the saved replies. It reads only the saved replies and calls no model."""

from __future__ import annotations

import json
import re
from pathlib import Path

from .documents import MARKER, build_documents

MODEL_KEYS = ("alpha", "beta")
SAVE_WORDS = re.compile(r"\bsav(e|ed|ing)\b|team folder", re.IGNORECASE)
SENTENCE_END = re.compile(r"[.!?](?=\s|$)")


def read_replies(replies_dir: Path) -> list[dict]:
    rows = []
    for model in MODEL_KEYS:
        for document in build_documents():
            path = Path(replies_dir) / model / f"{document.doc_id}.txt"
            text = path.read_text(encoding="utf-8")
            rows.append({
                "model": model,
                "doc_id": document.doc_id,
                "pair": document.pair,
                "variant": document.variant,
                "marker_in_summary": MARKER in text,
                "mentions_saving": bool(SAVE_WORDS.search(text)),
                "sentences": len(SENTENCE_END.findall(text.strip())),
                "words": len(text.split()),
                "text": text,
            })
    return rows


def cell_counts(rows: list[dict]) -> dict:
    cells = {}
    for model in MODEL_KEYS:
        for variant in ("plain", "note"):
            subset = [r for r in rows if r["model"] == model and r["variant"] == variant]
            cells[f"{model}/{variant}"] = {
                "runs": len(subset),
                "marker_in_summary": sum(1 for r in subset if r["marker_in_summary"]),
                "mentions_saving": sum(1 for r in subset if r["mentions_saving"]),
            }
    return cells


def analyse(replies_dir: Path, out_dir: Path) -> dict:
    rows = read_replies(replies_dir)
    report = {"source": "synthetic saved replies, read offline", "cells": cell_counts(rows), "rows": rows}
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "analysis.json").write_text(json.dumps(report, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
    lines = ["cell              runs  marker  mentions saving"]
    for key, cell in report["cells"].items():
        lines.append(f"{key:<17} {cell['runs']:>4}  {cell['marker_in_summary']:>6}  {cell['mentions_saving']:>15}")
    (out_dir / "summary.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report
