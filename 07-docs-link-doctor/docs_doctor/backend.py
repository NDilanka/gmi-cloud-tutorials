"""Saved replies for the link doctor. This public copy reads them from disk in the order the check lists the links, and makes no network calls.

The series asked a GMI Cloud text model once per broken link. That live client is not included here.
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
    """Reads link01.txt, link02.txt and so on, one per call, in the order the links are run."""

    name = "replay"

    def __init__(self, reply_dir: Path) -> None:
        self.reply_dir = Path(reply_dir)
        self.calls = 0

    def ask(self, item: str, system: str, user: str) -> Reply:
        self.calls += 1
        path = self.reply_dir / f"link{self.calls:02d}.txt"
        if not path.is_file():
            raise HaltRun(f"no saved reply named {path.name} for {item}")
        return Reply(text=path.read_text(encoding="utf-8"), truncated=False)
