"""Saved replies for the sketch pipeline. This public copy reads them from disk and makes no network calls.

The series sent each sketch to a vision model with the request in prompt.py. That live client and its usage tracking are
not included here.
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
    """Reads the saved reply named after each sketch (sketch_01.png -> sketch_01.txt)."""

    name = "replay"

    def __init__(self, reply_dir: Path) -> None:
        self.reply_dir = Path(reply_dir)

    def extract(self, image: Path) -> Reply:
        path = self.reply_dir / f"{Path(image).stem}.txt"
        if not path.is_file():
            raise HaltRun(f"no saved reply named {path.name}")
        return Reply(text=path.read_text(encoding="utf-8"), truncated=False)
