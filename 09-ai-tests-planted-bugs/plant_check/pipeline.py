"""Asks the model for expectations, one call per function, checks the reply and each case, and writes the accepted cases. A backend error or a refused reply stops the run at once; nothing is retried."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .backend import HaltRun
from .cases import MIN_ACCEPTED, ReplyRefused, parse_reply, validate_cases
from .fixtures_spec import FUNCTIONS
from .specs import SYSTEM_PROMPT, user_prompt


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


class StopRun(RuntimeError):
    def __init__(self, item: str, message: str) -> None:
        super().__init__(message)
        self.item = item


def run_generation(backend, out_dir: Path, log: RunLog) -> dict:
    out_dir = Path(out_dir)
    accepted_by_name: dict[str, list[dict]] = {}
    status, stopped_at = "complete", None
    log.write(f"START functions={len(FUNCTIONS)} model={backend.model}")
    try:
        for name in FUNCTIONS:
            item = f"cases:{name}"
            try:
                reply = backend.ask(item, SYSTEM_PROMPT, user_prompt(name))
            except HaltRun as exc:
                raise StopRun(item, str(exc)) from None
            _save(out_dir / "replies" / f"{name}.txt", reply.text)
            if reply.truncated:
                raise StopRun(item, "the reply hit the token limit")
            if not reply.text.strip():
                raise StopRun(item, "the reply was empty")
            try:
                raw_cases = parse_reply(reply.text)
            except ReplyRefused as exc:
                raise StopRun(item, f"refused reply ({exc.code}): {exc.detail}") from None
            accepted, rejected = validate_cases(name, raw_cases)
            if len(accepted) < MIN_ACCEPTED:
                raise StopRun(item, f"only {len(accepted)} usable cases")
            _save(out_dir / "cases" / f"{name}.json", json.dumps({"function": name, "accepted": accepted, "rejected": rejected}, indent=2) + "\n")
            log.write(f"CASES {name} accepted={len(accepted)} rejected={len(rejected)}")
            for case in rejected:
                log.write(f"REJECTED {name} case {case['index']}: {case['reason']}")
            accepted_by_name[name] = accepted
    except StopRun as exc:
        status, stopped_at = "stopped", exc.item
        log.write(f"STOPPED at {exc.item}: {exc}. The run stops at the first error or refused reply, and nothing is retried.")
    log.write(f"SUMMARY status={status} functions={len(accepted_by_name)}")
    return {"status": status, "stopped_at": stopped_at, "accepted": accepted_by_name}


def _save(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
