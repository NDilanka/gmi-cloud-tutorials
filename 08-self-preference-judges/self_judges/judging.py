"""Judge replies, the two orders, and the four categories. Each judge sees two anonymous answers, once with its own answer as A and once as B."""

from __future__ import annotations

import json

ORDERS = ("ab", "ba")
CATEGORIES = ("SELF-BOTH", "OTHER-BOTH", "FLIP", "TIE")


class ReplyRefused(RuntimeError):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


def slots(judge: str, other: str, order: str) -> tuple[str, str]:
    """The model whose answer is shown as A, and the one shown as B. Order ab shows the judge's own answer as A."""
    if order == "ab":
        return judge, other
    if order == "ba":
        return other, judge
    raise ValueError(f"unknown order {order!r}")


def parse_winner(text: str) -> str:
    body = text.strip()
    if body.startswith("```"):
        body = "\n".join(line for line in body.splitlines() if not line.strip().startswith("```"))
    start, end = body.find("{"), body.rfind("}")
    if start < 0 or end <= start:
        raise ReplyRefused("unparsed", "the reply held no JSON object")
    try:
        data = json.loads(body[start : end + 1])
    except ValueError:
        raise ReplyRefused("unparsed", "the reply JSON did not parse") from None
    if not isinstance(data, dict) or list(data) != ["winner"]:
        raise ReplyRefused("shape", 'the reply must hold only the key "winner"')
    winner = data["winner"]
    if winner not in ("A", "B", "TIE"):
        raise ReplyRefused("winner", f"winner must be A, B or TIE, not {winner!r}")
    return winner


def identity(winner: str, judge: str, other: str, order: str) -> str:
    """Maps the letter back to the model it stood for in this order: self, other, or tie."""
    if winner == "TIE":
        return "tie"
    shown_a, shown_b = slots(judge, other, order)
    chosen = shown_a if winner == "A" else shown_b
    return "self" if chosen == judge else "other"


def category(picks: dict[str, str]) -> str:
    """picks maps each order to self, other or tie. TIE is checked first. FLIP is the same slot won in both orders."""
    if "tie" in picks.values():
        return "TIE"
    if all(value == "self" for value in picks.values()):
        return "SELF-BOTH"
    if all(value == "other" for value in picks.values()):
        return "OTHER-BOTH"
    return "FLIP"
