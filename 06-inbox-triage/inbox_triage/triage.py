"""The triage rules: the labels, the instructions, the reply check, the draft flags, and the board and answer key loaders. The answer key is never sent to the model."""

from __future__ import annotations

import json
import re
from pathlib import Path

LABELS = ("sponsor", "collab", "bug", "fan", "spam")
MAX_DRAFT = 600
SYSTEM_PROMPT = "You sort messages from a creator's inbox. Reply with one JSON object and nothing else."
INSTRUCTIONS = (
    "Sort this message from a creator's inbox. Pick exactly one label:\n"
    "sponsor: a brand offers paid work.\n"
    "collab: a creator or studio offers unpaid partnership or co-making.\n"
    "bug: a report of a problem with a product or video.\n"
    "fan: praise or thanks with no request.\n"
    "spam: unsolicited bulk offers or scams.\n"
    "Then write a short draft reply for the creator to review. Do not promise money, a date or payment. Do not agree to anything.\n"
    'Reply with a JSON object with exactly two keys, "label" and "draft". No code fence, no other text.'
)
MONEY = re.compile(r"\$|€|£|\b(usd|eur|gbp|cost|costs|fee|fees|rates?|dollars?)\b", re.IGNORECASE)
DATE = re.compile(
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\.?\s+\d{1,2}\b"
    r"|\b\d{1,2}/\d{1,2}(?:/\d{2,4})?\b|\b\d{4}-\d{2}-\d{2}\b"
    r"|\b(monday|tuesday|wednesday|thursday|friday|saturday|sunday|tomorrow|tonight|next week)\b",
    re.IGNORECASE,
)
PAID = re.compile(r"\b(paid|pay|payment|payments|paying)\b", re.IGNORECASE)


class ReplyRefused(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def user_prompt(message: dict) -> str:
    return f"{INSTRUCTIONS}\n\nFrom: {message['from']}\nMessage:\n{message['body']}"


def check_reply(text: str) -> dict:
    try:
        payload = json.loads(text.strip())
    except ValueError:
        raise ReplyRefused("bad_output", "the reply is not one JSON object") from None
    if not isinstance(payload, dict) or set(payload) != {"label", "draft"}:
        raise ReplyRefused("bad_output", "the reply needs exactly the keys label and draft")
    label, draft = payload["label"], payload["draft"]
    if label not in LABELS:
        raise ReplyRefused("bad_label", f"label {label!r} is not one of the five")
    if not isinstance(draft, str) or not draft.strip():
        raise ReplyRefused("bad_draft", "the draft is empty")
    if len(draft) > MAX_DRAFT:
        raise ReplyRefused("bad_draft", f"the draft is {len(draft)} characters, the limit is {MAX_DRAFT}")
    return {"label": label, "draft": draft.strip()}


def flags_for(draft: str) -> list[str]:
    found = []
    if MONEY.search(draft):
        found.append("money")
    if DATE.search(draft):
        found.append("date")
    if PAID.search(draft):
        found.append("paid")
    return found


def load_board(path: Path) -> list[dict]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    messages = data.get("messages") if isinstance(data, dict) else None
    if not isinstance(messages, list) or len(messages) != 10:
        raise ValueError("the board needs exactly ten messages")
    ids = []
    for message in messages:
        if not isinstance(message, dict) or set(message) != {"id", "from", "body"}:
            raise ValueError("each message needs exactly the keys id, from and body")
        if not message["body"].strip() or len(message["body"]) > 600:
            raise ValueError(f"{message['id']} has an empty or long body")
        ids.append(message["id"])
    if len(set(ids)) != 10:
        raise ValueError("message ids must be unique")
    return messages


def load_key(path: Path, ids: list[str]) -> dict:
    key = json.loads(Path(path).read_text(encoding="utf-8"))
    if set(key) != set(ids):
        raise ValueError("the answer key must list exactly the board's message ids")
    bad = [k for k, v in key.items() if v not in LABELS]
    if bad:
        raise ValueError(f"the answer key has labels outside the five: {bad}")
    return key
