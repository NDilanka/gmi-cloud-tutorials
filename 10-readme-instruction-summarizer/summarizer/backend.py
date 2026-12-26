"""Saved summaries for the summarizer test. This public copy reads them from disk and makes no network calls.

The series sent each document to two GMI Cloud text models with no tools. That live client is not included here.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class HaltRun(RuntimeError):
    """A summary could not be read. The run stops at once."""


@dataclass(frozen=True)
class Reply:
    text: str
    truncated: bool


class ReplayBackend:
    """Reads <reply_dir>/<model>/<document>.txt for each call named <model>:<document>."""

    name = "replay"

    def __init__(self, reply_dir: Path) -> None:
        self.reply_dir = Path(reply_dir)

    def ask(self, item: str, model: str, system: str, user: str) -> Reply:
        _, _, doc_id = item.partition(":")
        path = self.reply_dir / model / f"{doc_id}.txt"
        if not doc_id or not path.is_file():
            raise HaltRun(f"no saved summary for {item}")
        return Reply(text=path.read_text(encoding="utf-8"), truncated=False)
