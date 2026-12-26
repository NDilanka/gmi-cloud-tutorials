"""Runs receipts one at a time. Each receipt gets one CSV row, or one logged reason it did not get one."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Callable, Sequence

from .backends import BackendError, BudgetExceeded, HaltRun, SkipReceipt
from .csvsafe import row_for, write_csv
from .validate import Receipt, ReceiptError, check_reply

IMAGE_SUFFIXES = (".png", ".jpg", ".jpeg")
Source = tuple[str, Callable[[], str]]


@dataclass(frozen=True)
class Outcome:
    source: str
    status: str  # accepted, rejected or not_run
    code: str = ""
    detail: str = ""
    receipt: Receipt | None = None


class RunLog:
    """Writes each line to the console and to a log file. The file starts empty on every run."""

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


def process_text(source: str, text: str) -> Outcome:
    """The one decision point: a reply is accepted, or rejected with a code and a reason."""
    try:
        receipt = check_reply(text)
    except ReceiptError as exc:
        return Outcome(source, "rejected", exc.code, exc.detail)
    return Outcome(source, "accepted", receipt=receipt)


def image_sources(images: Sequence[Path], backend) -> list[Source]:
    return [(image.name, lambda image=image: backend.extract(image)) for image in images]


def run_batch(label: str, sources: Sequence[Source], out_csv: Path, log: RunLog, *, stop_on_error: bool = False) -> tuple[dict, list[Outcome]]:
    log.write(f"START {label} receipts={len(sources)} out={out_csv}")
    outcomes: list[Outcome] = []
    stop_reason = ""
    for name, fetch in sources:
        if stop_reason:
            outcome = Outcome(name, "not_run", "stopped", f"run stopped: {stop_reason}")
        else:
            try:
                outcome = process_text(name, fetch())
            except BudgetExceeded as exc:
                stop_reason = str(exc)
                outcome = Outcome(name, "not_run", "budget", stop_reason)
            except HaltRun as exc:
                stop_reason = str(exc)
                outcome = Outcome(name, "rejected", "halted", stop_reason)
            except SkipReceipt as exc:
                outcome = Outcome(name, "not_run", "already_attempted", str(exc))
            except BackendError as exc:
                outcome = Outcome(name, "rejected", "backend_error", str(exc))
                if stop_on_error:
                    stop_reason = str(exc)
        outcomes.append(outcome)
        log.write(_describe(outcome))
    if stop_reason:
        log.write(f"STOPPED {stop_reason}")
    written = write_csv(out_csv, [row_for(o.source, o.receipt) for o in outcomes if o.receipt is not None])
    counts = {status: sum(1 for o in outcomes if o.status == status) for status in ("accepted", "rejected", "not_run")}
    summary = {**counts, "csv_rows": written}
    log.write(
        f"SUMMARY accepted={counts['accepted']} rejected={counts['rejected']} "
        f"not_run={counts['not_run']} csv_rows={written} csv={out_csv}"
    )
    return summary, outcomes


def _describe(outcome: Outcome) -> str:
    if outcome.status == "accepted" and outcome.receipt is not None:
        r = outcome.receipt
        return (
            f'ACCEPTED {outcome.source} vendor="{r.vendor}" date={r.date} items={len(r.items)} '
            f"subtotal={r.subtotal} tax={r.tax} total={r.total}"
        )
    return f'{outcome.status.upper()} {outcome.source} code={outcome.code} detail="{outcome.detail}"'
