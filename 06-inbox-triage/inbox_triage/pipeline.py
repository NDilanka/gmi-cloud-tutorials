"""Runs the messages one at a time. A reply is kept only if it passes the check. A backend error or a refused reply stops the run, and the messages after it are marked not run. Nothing is retried."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Sequence

from .backend import HaltRun, Reply
from .triage import ReplyRefused, check_reply, flags_for


@dataclass(frozen=True)
class Outcome:
    message: str
    status: str  # accepted, rejected, error or not_run
    code: str = ""
    detail: str = ""
    label: str = ""
    draft: str = ""
    flags: tuple = field(default_factory=tuple)

    def as_dict(self) -> dict:
        data = asdict(self)
        data["flags"] = list(self.flags)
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


def run_messages(messages: Sequence[dict], backend, out_dir: Path, log: RunLog) -> list[Outcome]:
    replies_dir = Path(out_dir) / "replies"
    replies_dir.mkdir(parents=True, exist_ok=True)
    log.write(f"START messages={len(messages)} out={out_dir}")
    outcomes: list[Outcome] = []
    stop_after = ""
    for message in messages:
        if stop_after:
            outcome = Outcome(message["id"], "not_run", "stopped", f"the run stopped after {stop_after}")
        else:
            outcome = _one(message, backend, replies_dir)
            if outcome.status != "accepted":
                stop_after = message["id"]
                log.write(f"STOPPED after {message['id']}: the first error or refused reply stops the run, and no retry is made")
        outcomes.append(outcome)
        log.write(_describe(outcome))
    counts = {status: sum(1 for o in outcomes if o.status == status) for status in ("accepted", "rejected", "error", "not_run")}
    log.write("SUMMARY " + " ".join(f"{k}={v}" for k, v in counts.items()))
    return outcomes


def _one(message: dict, backend, replies_dir: Path) -> Outcome:
    try:
        reply: Reply = backend.triage(message)
    except HaltRun as exc:
        return Outcome(message["id"], "error", "backend_error", str(exc))
    (replies_dir / f"{message['id']}.txt").write_text(reply.text, encoding="utf-8")
    if reply.truncated:
        return Outcome(message["id"], "rejected", "truncated", "the reply hit the token limit")
    try:
        result = check_reply(reply.text)
    except ReplyRefused as exc:
        return Outcome(message["id"], "rejected", exc.code, exc.detail)
    return Outcome(
        message["id"], "accepted", label=result["label"], draft=result["draft"], flags=tuple(flags_for(result["draft"])),
    )


def _describe(outcome: Outcome) -> str:
    if outcome.status == "accepted":
        flags = ", ".join(outcome.flags) if outcome.flags else "none"
        return f"ACCEPTED {outcome.message} label={outcome.label} draft flags={flags}"
    return f'{outcome.status.upper()} {outcome.message} code={outcome.code} detail="{outcome.detail}"'
