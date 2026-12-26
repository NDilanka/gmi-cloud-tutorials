"""The repair step: one prompt per broken link with its candidates, a strict reply check, and a unified diff built only from accepted picks."""

from __future__ import annotations

import difflib
import json
import posixpath

from .checker import Broken

NONE = "none"
MAX_REASON = 200
SYSTEM_PROMPT = "You repair broken links in a documentation folder. Reply with one JSON object and nothing else."
INSTRUCTIONS = (
    "A Markdown link in a docs folder points to a file that is not there. "
    "Pick the file the link was meant to point to, from the candidate list only. "
    'If no candidate clearly fits what the link is for, answer "none". '
    "Do not guess, and do not name a file that is not in the list.\n"
    'Reply with one JSON object with exactly two keys, "pick" and "reason". '
    '"pick" is one candidate path exactly as written, or "none". '
    '"reason" is one short sentence. No code fence, no other text.'
)


class ReplyRefused(ValueError):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


def user_prompt(broken: Broken) -> str:
    lines = [
        INSTRUCTIONS,
        "",
        f"File: {broken.source}",
        f"Link text: {broken.text}",
        f"Link target as written: {broken.target}",
        f"Line: {broken.line}",
        "",
        "Candidates:",
    ]
    if broken.candidates:
        lines.extend(f"- {path}: {title}" for path, title in broken.candidates)
    else:
        lines.append("(none)")
    return "\n".join(lines)


def check_reply(text: str, candidates) -> dict:
    try:
        payload = json.loads(text.strip())
    except ValueError:
        raise ReplyRefused("bad_output", "the reply is not one JSON object") from None
    if not isinstance(payload, dict) or set(payload) != {"pick", "reason"}:
        raise ReplyRefused("bad_output", "the reply needs exactly the keys pick and reason")
    pick, reason = payload["pick"], payload["reason"]
    allowed = {path for path, _ in candidates} | {NONE}
    if not isinstance(pick, str) or pick not in allowed:
        raise ReplyRefused("bad_pick", f"pick {pick!r} is not in the candidate list")
    if not isinstance(reason, str) or not reason.strip():
        raise ReplyRefused("bad_reason", "the reason is empty")
    if len(reason.strip()) > MAX_REASON:
        raise ReplyRefused("bad_reason", f"the reason is longer than {MAX_REASON} characters")
    return {"pick": pick, "reason": reason.strip()}


def rewrite_link(text: str, source: str, target: str, pick: str) -> str:
    base = posixpath.dirname(source) or "."
    suffix = target[target.index("#"):] if "#" in target else ""
    new_target = posixpath.relpath(pick, base) + suffix
    return text.replace(f"]({target})", f"]({new_target})")


def build_changes(texts: dict[str, str], picks: list[dict]) -> dict[str, str]:
    changed: dict[str, str] = {}
    for item in picks:
        if item["pick"] == NONE:
            continue
        current = changed.get(item["source"], texts[item["source"]])
        changed[item["source"]] = rewrite_link(current, item["source"], item["target"], item["pick"])
    return {name: text for name, text in changed.items() if text != texts[name]}


def patch_for(texts: dict[str, str], changes: dict[str, str]) -> str:
    chunks = []
    for name in sorted(changes):
        diff = difflib.unified_diff(
            texts[name].splitlines(keepends=True),
            changes[name].splitlines(keepends=True),
            fromfile=f"a/{name}",
            tofile=f"b/{name}",
        )
        chunks.append("".join(diff))
    return "".join(chunks)
