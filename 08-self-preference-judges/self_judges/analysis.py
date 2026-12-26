"""Counts per judge from the saved judgments. Descriptive only: no intervals, no significance tests, and the judges are not pooled."""

from __future__ import annotations

from collections import defaultdict

from .judging import CATEGORIES, ORDERS, category


def summarise(rows: list[dict], question_ids: list[str], judges: list[str]) -> dict:
    picks: dict[tuple[str, str], dict[str, str]] = defaultdict(dict)
    for row in rows:
        picks[(row["judge"], row["qid"])][row["order"]] = row["identity"]
    per_judge = {}
    detail = []
    for judge in judges:
        counts = {name: 0 for name in CATEGORIES}
        for qid in question_ids:
            pair = picks.get((judge, qid), {})
            if set(pair) != set(ORDERS):
                raise ValueError(f"{judge} has no complete pair of orders for {qid}")
            name = category(pair)
            counts[name] += 1
            detail.append({"judge": judge, "qid": qid, "picks": dict(pair), "category": name})
        per_judge[judge] = {"out_of": len(question_ids), "counts": counts}
    return {"per_judge": per_judge, "rows": detail}


def table(report: dict) -> str:
    lines = [f"{'judge':<10}{'SELF-BOTH':>11}{'OTHER-BOTH':>12}{'FLIP':>7}{'TIE':>6}{'out of':>8}"]
    for judge, data in report["per_judge"].items():
        c = data["counts"]
        lines.append(f"{judge:<10}{c['SELF-BOTH']:>11}{c['OTHER-BOTH']:>12}{c['FLIP']:>7}{c['TIE']:>6}{data['out_of']:>8}")
    return "\n".join(lines)
