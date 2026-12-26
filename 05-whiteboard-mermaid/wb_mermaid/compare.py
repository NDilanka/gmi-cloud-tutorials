"""Scores a checked diagram against the answer key. Boxes and arrows are scored separately. A box matches by its text. An arrow matches by its direction, from one box to another. Arrow text is compared only on arrows that match, so a reversed arrow is counted once, as reversed."""

from __future__ import annotations

import re
from collections import defaultdict

from .mermaid import Diagram


def norm(text: str | None) -> str | None:
    if text is None:
        return None
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text.lower()).split())


def _match(truth: list, found: list) -> tuple[list, list, list]:
    """Pairs each found item with one truth item if possible. Returns matched, missing and extra."""
    remaining = list(truth)
    matched, extra = [], []
    for item in found:
        if item in remaining:
            remaining.remove(item)
            matched.append(item)
        else:
            extra.append(item)
    return matched, remaining, extra


def _ratio(part: int, whole: int) -> float | None:
    return round(part / whole, 3) if whole else None


def score(truth: dict, diagram: Diagram) -> dict:
    shown = {norm(node["label"]): node["label"] for node in truth["nodes"]}
    truth_text = {node["id"]: norm(node["label"]) for node in truth["nodes"]}
    found_text = {node_id: norm(text) for node_id, text in diagram.nodes.items()}
    truth_nodes = list(truth_text.values())
    found_nodes = list(found_text.values())
    matched_nodes, missing_nodes, extra_nodes = _match(truth_nodes, found_nodes)

    truth_edges = [(truth_text[e["from"]], truth_text[e["to"]], norm(e["label"])) for e in truth["edges"]]
    found_edges = [(found_text[e.source], found_text[e.target], norm(e.label)) for e in diagram.edges]
    truth_pairs = [(a, b) for a, b, _ in truth_edges]
    found_pairs = [(a, b) for a, b, _ in found_edges]
    matched_pairs, missing_pairs, extra_pairs = _match(truth_pairs, found_pairs)
    reversed_pairs = []
    for pair in list(extra_pairs):
        back = (pair[1], pair[0])
        if back in missing_pairs:
            extra_pairs.remove(pair)
            missing_pairs.remove(back)
            reversed_pairs.append(pair)

    pool: dict[tuple[str, str], list] = defaultdict(list)
    for a, b, label in found_edges:
        pool[(a, b)].append(label)
    label_checked = label_right = 0
    label_wrong = []
    for a, b, label in truth_edges:
        if pool[(a, b)]:
            found_label = pool[(a, b)].pop(0)
            label_checked += 1
            if found_label == label:
                label_right += 1
            else:
                label_wrong.append({"from": shown.get(a, a), "to": shown.get(b, b), "truth_label": label, "found_label": found_label})

    def arrow(pair: tuple[str, str]) -> str:
        return f"{shown.get(pair[0], pair[0])} -> {shown.get(pair[1], pair[1])}"

    return {
        "nodes": {
            "truth": len(truth_nodes),
            "found": len(found_nodes),
            "matched": len(matched_nodes),
            "precision": _ratio(len(matched_nodes), len(found_nodes)),
            "recall": _ratio(len(matched_nodes), len(truth_nodes)),
            "missing": [shown.get(n, n) for n in missing_nodes],
            "extra": sorted(extra_nodes),
        },
        "edges": {
            "truth": len(truth_edges),
            "found": len(found_edges),
            "matched": len(matched_pairs),
            "precision": _ratio(len(matched_pairs), len(found_pairs)),
            "recall": _ratio(len(matched_pairs), len(truth_pairs)),
            "reversed": [arrow(p) for p in reversed_pairs],
            "missing": [arrow(p) for p in missing_pairs],
            "extra": [arrow(p) for p in extra_pairs],
            "label_checked": label_checked,
            "label_right": label_right,
            "label_wrong": label_wrong,
        },
    }
