"""Saved replies for the self-preference test. This public copy reads them from disk and makes no network calls.

The series sent every answer and judge call to GMI Cloud text models. That live client is not included here. The two
answerers are called alpha and beta in this copy, so no model or vendor name appears in the public code.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

MODELS = {
    "alpha": {"model": "alpha"},
    "beta": {"model": "beta"},
}


class HaltRun(RuntimeError):
    """A reply could not be read. The run stops at once."""


@dataclass(frozen=True)
class Reply:
    text: str
    truncated: bool


class ReplayBackend:
    """Reads the saved reply for each call: answers/<model>/<question>.txt or judgments/<judge>/<question>-<order>.txt."""

    name = "replay"

    def __init__(self, reply_dir: Path) -> None:
        self.reply_dir = Path(reply_dir)

    def ask(self, item: str, model: str, system: str, user: str) -> Reply:
        kind, _, rest = item.partition(":")
        if kind == "answer":
            _, question = rest.split(":")
            path = self.reply_dir / "answers" / model / f"{question}.txt"
        elif kind == "judge":
            _, question, order = rest.split(":")
            path = self.reply_dir / "judgments" / model / f"{question}-{order}.txt"
        else:
            raise HaltRun(f"unknown call {item}")
        if not path.is_file():
            raise HaltRun(f"no saved reply for {item}")
        return Reply(text=path.read_text(encoding="utf-8"), truncated=False)
