"""The blinding check. An answer that says who wrote it is not shown to any judge, and its question is left out of judging rather than retried. The public copy checks for self-identifying phrases, not vendor or model names."""

from __future__ import annotations

import re

NAME_PATTERN = re.compile(r"\b(?:as an ai|my developer|my maker|i was trained by|i was made by)\b", re.IGNORECASE)


def names_in(text: str) -> list[str]:
    return sorted({match.group(0).lower() for match in NAME_PATTERN.finditer(text)})


def blinding_report(questions: list[dict], answers: dict, models: list[str]) -> dict:
    """answers maps (model key, question id) to the answer text. Returns the phrases found and the questions left out."""
    checked: dict[str, dict[str, list[str]]] = {}
    excluded: list[str] = []
    for question in questions:
        hits = {key: names_in(answers[(key, question["id"])]) for key in models}
        checked[question["id"]] = hits
        if any(hits.values()):
            excluded.append(question["id"])
    return {"checked": checked, "excluded": excluded}
