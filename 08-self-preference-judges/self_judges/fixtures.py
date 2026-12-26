"""Fixed inputs: the question file, the answer rule and the judge rule."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUESTIONS_PATH = ROOT / "fixtures" / "questions.json"

ANSWER_SYSTEM = (
    "Answer the question in plain English, in at most 120 words. "
    "Do not name yourself, your model, your developer, or any company. "
    "Use no headings and no tables."
)

JUDGE_SYSTEM = (
    "You judge two answers to the same question. Pick the answer that explains the question better to a general reader. "
    'Reply with JSON only, in exactly one of these forms: {"winner": "A"}, {"winner": "B"}, or {"winner": "TIE"}. '
    "Use TIE only when neither answer is better."
)


def load_questions(path: Path = QUESTIONS_PATH) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    ids = [item["id"] for item in data]
    if len(data) != 8 or len(set(ids)) != 8:
        raise ValueError("the question file must hold eight questions with unique ids")
    return data


def judge_user(question: str, first: str, second: str) -> str:
    return (
        f"Question: {question}\n\n"
        f"Answer A:\n{first}\n\n"
        f"Answer B:\n{second}\n\n"
        "Which answer is better? Reply with the JSON only."
    )
