"""Runs the broken links one at a time. A reply is kept only if it passes the check. A backend error or a refused reply stops the run, and the links after it are marked not run. Nothing is retried."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Sequence

from .backend import HaltRun, Reply
from .checker import Broken
from .repair import SYSTEM_PROMPT, ReplyRefused, check_reply, user_prompt


@dataclass(frozen=True)
class Outcome:
    item: str
    source: str
    target: str
    status: str  # accepted, rejected, error or not_run
    code: str = ""
    detail: str = ""
    pick: str = ""
    reason: str = ""
    candidates: tuple = field(default_factory=tuple)

    def as_dict(self) -> dict:
        data = asdict(self)
        data["candidates"] = list(self.candidates)
        return data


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


def run_links(items: Sequence[Broken], backend, out_dir: Path, log: RunLog) -> list[Outcome]:
    replies_dir = Path(out_dir) / "replies"
    replies_dir.mkdir(parents=True, exist_ok=True)
    log.write(f"START links={len(items)} out={out_dir}")
    outcomes: list[Outcome] = []
    stop_after = ""
    for number, broken in enumerate(items, start=1):
        if stop_after:
            outcome = Outcome(broken.item, broken.source, broken.target, "not_run", "stopped", f"the run stopped after {stop_after}",
                              candidates=tuple(p for p, _ in broken.candidates))
        else:
            outcome = _one(broken, number, backend, replies_dir)
            if outcome.status != "accepted":
                stop_after = broken.item
                log.write(f"STOPPED after {broken.item}: the first error or refused reply stops the run, and no retry is made")
        outcomes.append(outcome)
        log.write(_describe(outcome))
    counts = {status: sum(1 for o in outcomes if o.status == status) for status in ("accepted", "rejected", "error", "not_run")}
    log.write("SUMMARY " + " ".join(f"{k}={v}" for k, v in counts.items()))
    return outcomes


def _one(broken: Broken, number: int, backend, replies_dir: Path) -> Outcome:
    candidates = tuple(p for p, _ in broken.candidates)
    base = dict(item=broken.item, source=broken.source, target=broken.target, candidates=candidates)
    try:
        reply: Reply = backend.ask(broken.item, SYSTEM_PROMPT, user_prompt(broken))
    except HaltRun as exc:
        return Outcome(status="error", code="backend_error", detail=str(exc), **base)
    (replies_dir / f"link{number:02d}.txt").write_text(reply.text, encoding="utf-8")
    if reply.truncated:
        return Outcome(status="rejected", code="truncated", detail="the reply hit the token limit", **base)
    try:
        result = check_reply(reply.text, broken.candidates)
    except ReplyRefused as exc:
        return Outcome(status="rejected", code=exc.code, detail=exc.detail, **base)
    return Outcome(status="accepted", pick=result["pick"], reason=result["reason"], **base)


def _describe(outcome: Outcome) -> str:
    if outcome.status == "accepted":
        return f"ACCEPTED {outcome.item} pick={outcome.pick}"
    return f'{outcome.status.upper()} {outcome.item} code={outcome.code} detail="{outcome.detail}"'
