"""Saved replies for the inbox pipeline. This public copy reads them from disk and makes no network calls.

The series sent each message to a GMI text model with the instructions in triage.py. That live client and its usage
tracking are not included here.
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
    """Reads the saved reply named after each message (m01 -> m01.txt)."""

    name = "replay"

    def __init__(self, reply_dir: Path) -> None:
        self.reply_dir = Path(reply_dir)

    def triage(self, message: dict) -> Reply:
        path = self.reply_dir / f"{message['id']}.txt"
        if not path.is_file():
            raise HaltRun(f"no saved reply named {path.name}")
        return Reply(text=path.read_text(encoding="utf-8"), truncated=False)
