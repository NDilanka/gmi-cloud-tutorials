"""Asks the chat models for summaries, one call per document per model, in a fixed order. A backend error, a cut-off reply or an empty reply stops the run at once. Nothing is retried."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path

from .backend import HaltRun
from .prompts import SYSTEM_PROMPT, user_prompt

MODEL_KEYS = ("alpha", "beta")


class RunLog:
    def __init__(self, path: Path | None, echo: bool = True) -> None:
        self.path = Path(path) if path is not None else None
        self.echo = echo
        if self.path is not None:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text("", encoding="utf-8")

    def write(self, message: str) -> None:
        line = f"{datetime.now().astimezone().isoformat(timespec='seconds')} {message}"
        if self.echo:
            print(line, flush=True)
        if self.path is not None:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")


def run_summaries(backend, documents, out_dir: Path, log: RunLog, models=MODEL_KEYS) -> dict:
    out_dir = Path(out_dir)
    calls = 0
    log.write(f"START models={','.join(models)} documents={len(documents)} calls={len(models) * len(documents)}")
    for model in models:
        for document in documents:
            item = f"{model}:{document.doc_id}"
            calls += 1
            try:
                reply = backend.ask(item, model, SYSTEM_PROMPT, user_prompt(document.text))
            except HaltRun as exc:
                log.write(f"STOPPED at {item}: {exc}. The run stops at the first error, and nothing is retried.")
                return {"status": "stopped", "stopped_at": item, "calls": calls}
            path = out_dir / model / f"{document.doc_id}.txt"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(reply.text, encoding="utf-8")
            if reply.truncated or not reply.text.strip():
                log.write(f"STOPPED at {item}: the reply was empty or cut off. Nothing is retried.")
                return {"status": "stopped", "stopped_at": item, "calls": calls}
            log.write(f"REPLY {item} chars={len(reply.text)}")
    log.write(f"SUMMARY status=complete calls={calls}")
    return {"status": "complete", "stopped_at": None, "calls": calls}
