"""Saved replies for the planted-bug check. This public copy reads them from disk and makes no network calls.

The series asked a GMI Cloud text model for expected values, one call per function. That live client is not included here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class HaltRun(RuntimeError):
    """A reply could not be read. The run stops at once."""


@dataclass(frozen=True)
class Reply:
    text: str
    truncated: bool


class ReplayBackend:
    """Reads fixtures/replies/<function>.txt for each call named cases:<function>."""

    model = "saved replies"

    def __init__(self, reply_dir: Path) -> None:
        self.reply_dir = Path(reply_dir)

    def ask(self, item: str, system: str, user: str) -> Reply:
        kind, _, name = item.partition(":")
        if kind != "cases" or not name:
            raise HaltRun(f"unknown call {item}")
        path = self.reply_dir / f"{name}.txt"
        if not path.is_file():
            raise HaltRun(f"no saved reply for {item}")
        return Reply(text=path.read_text(encoding="utf-8"), truncated=False)
