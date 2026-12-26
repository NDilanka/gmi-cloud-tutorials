"""Runs the sketches one at a time. A reply is kept only if the Mermaid check passes. Any error, including a refused reply, stops the run, and the sketches after it are marked not run."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Sequence

from . import mermaid
from .backend import HaltRun, Reply


@dataclass(frozen=True)
class Outcome:
    sketch: str
    status: str  # accepted, rejected, error or not_run
    code: str = ""
    detail: str = ""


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


def run_sketches(images: Sequence[Path], backend, out_dir: Path, log: RunLog) -> list[Outcome]:
    replies_dir = Path(out_dir) / "replies"
    mermaid_dir = Path(out_dir) / "mermaid"
    replies_dir.mkdir(parents=True, exist_ok=True)
    mermaid_dir.mkdir(parents=True, exist_ok=True)
    log.write(f"START sketches={len(images)} out={out_dir}")
    outcomes: list[Outcome] = []
    stop_after = ""
    for image in images:
        if stop_after:
            outcome = Outcome(image.name, "not_run", "stopped", f"the run stopped after {stop_after}")
        else:
            outcome = _one(image, backend, replies_dir, mermaid_dir)
            if outcome.status != "accepted":
                stop_after = image.name
                log.write(f"STOPPED after {image.name}: the first error stops the run, and no retry is made")
        outcomes.append(outcome)
        log.write(_describe(outcome))
    counts = {status: sum(1 for o in outcomes if o.status == status) for status in ("accepted", "rejected", "error", "not_run")}
    log.write("SUMMARY " + " ".join(f"{k}={v}" for k, v in counts.items()))
    return outcomes


def _one(image: Path, backend, replies_dir: Path, mermaid_dir: Path) -> Outcome:
    try:
        reply: Reply = backend.extract(image)
    except HaltRun as exc:
        return Outcome(image.name, "error", "backend_error", str(exc))
    (replies_dir / f"{image.stem}.txt").write_text(reply.text, encoding="utf-8")
    if reply.truncated:
        return Outcome(image.name, "rejected", "truncated", "the reply hit the token limit")
    try:
        diagram = mermaid.check(reply.text)
    except mermaid.MermaidError as exc:
        return Outcome(image.name, "rejected", exc.code, exc.detail)
    (mermaid_dir / f"{image.stem}.mmd").write_text(mermaid.render(diagram), encoding="utf-8")
    return Outcome(image.name, "accepted")


def _describe(outcome: Outcome) -> str:
    if outcome.status == "accepted":
        return f"ACCEPTED {outcome.sketch} saved as mermaid/{Path(outcome.sketch).stem}.mmd"
    return f'{outcome.status.upper()} {outcome.sketch} code={outcome.code} detail="{outcome.detail}"'
