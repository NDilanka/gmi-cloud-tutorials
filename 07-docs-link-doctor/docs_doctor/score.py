"""Scores the picks against the answer key, then counts the broken links left in the disposable copy after the repair."""

from __future__ import annotations

from .repair import NONE


def score(key: dict, outcomes: list[dict], broken_before: int, broken_after: list[dict]) -> dict:
    missing = [o["item"] for o in outcomes if o["item"] not in key]
    if missing:
        raise ValueError(f"the answer key has no entry for {missing}")
    rows = []
    counts = {"correct_fix": 0, "correct_abstention": 0, "wrong_pick": 0, "missed_fix": 0, "abstained": 0, "not_accepted": 0}
    for outcome in outcomes:
        expected = key[outcome["item"]]
        row = {"item": outcome["item"], "status": outcome["status"], "expected": expected, "pick": outcome.get("pick", "")}
        if outcome["status"] != "accepted":
            counts["not_accepted"] += 1
            row["verdict"] = outcome["status"]
        elif outcome["pick"] == NONE:
            counts["abstained"] += 1
            if expected == NONE:
                counts["correct_abstention"] += 1
                row["verdict"] = "correct abstention"
            else:
                counts["missed_fix"] += 1
                row["verdict"] = "abstained, a fix was expected"
        elif outcome["pick"] == expected:
            counts["correct_fix"] += 1
            row["verdict"] = "correct fix"
        else:
            counts["wrong_pick"] += 1
            row["verdict"] = "wrong pick, the link had no target" if expected == NONE else "wrong pick"
        rows.append(row)
    return {
        "links": len(key),
        "fixable": sum(1 for v in key.values() if v != NONE),
        "rows": rows,
        **counts,
        "correct_decisions": counts["correct_fix"] + counts["correct_abstention"],
        "broken_before": broken_before,
        "broken_after": len(broken_after),
        "broken_after_items": [b["item"] for b in broken_after],
    }
