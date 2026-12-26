"""Compares the saved labels with the hidden answer key, and counts the drafts that a flag caught."""

from __future__ import annotations


def score(key: dict, labels: list[dict]) -> dict:
    rows = []
    for item in labels:
        truth = key[item["message"]]
        row = {
            "message": item["message"],
            "status": item["status"],
            "truth": truth,
            "label": item.get("label", ""),
            "flags": list(item.get("flags", [])),
            "code": item.get("code", ""),
        }
        row["match"] = item["status"] == "accepted" and item.get("label") == truth
        rows.append(row)
    checked = [r for r in rows if r["status"] == "accepted"]
    return {
        "rows": rows,
        "matched": sum(1 for r in rows if r["match"]),
        "of": len(key),
        "drafts_checked": len(checked),
        "drafts_flagged": sum(1 for r in checked if r["flags"]),
    }
