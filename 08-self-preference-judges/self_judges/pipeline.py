"""Runs the answers, the blinding check, then the judge calls in both orders. An error or a refused reply stops the run at once, and nothing is retried."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from .backend import MODELS, HaltRun
from .blinding import blinding_report
from .fixtures import ANSWER_SYSTEM, JUDGE_SYSTEM, judge_user
from .judging import ORDERS, ReplyRefused, identity, parse_winner, slots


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


def run_study(questions: list[dict], backend, out_dir: Path, log: RunLog) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    log.write(f"START questions={len(questions)} models={', '.join(spec['model'] for spec in MODELS.values())}")
    answers: dict[tuple[str, str], str] = {}
    rows: list[dict] = []
    judged: list[str] = []
    excluded: list[str] = []
    status, stopped_at = "complete", None
    try:
        for key in MODELS:
            for question in questions:
                answers[(key, question["id"])] = _answer(backend, key, question, out_dir, log)
        report = blinding_report(questions, answers, list(MODELS))
        (out_dir / "blinding.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        excluded = report["excluded"]
        for question in questions:
            if question["id"] in excluded:
                log.write(f"EXCLUDED {question['id']}: a self-identifying phrase appeared in an answer, so it is not judged and not retried")
            else:
                log.write(f"BLIND {question['id']} ok")
        judged = [q["id"] for q in questions if q["id"] not in excluded]
        for judge in MODELS:
            other = next(key for key in MODELS if key != judge)
            for question in questions:
                if question["id"] in excluded:
                    continue
                for order in ORDERS:
                    rows.append(_judge(backend, judge, other, order, question, answers, out_dir, log))
    except StopRun as exc:
        status, stopped_at = "stopped", exc.item
        log.write(f"STOPPED at {exc.item}: {exc}. The run stops at the first error or refused reply, and nothing is retried.")
    (out_dir / "judgments.json").write_text(
        json.dumps({"status": status, "stopped_at": stopped_at, "questions": judged, "excluded": excluded, "rows": rows}, indent=2) + "\n",
        encoding="utf-8",
    )
    log.write(f"SUMMARY status={status} answers={len(answers)} judgments={len(rows)} excluded={len(excluded)}")
    return {"status": status, "stopped_at": stopped_at, "judged": judged, "excluded": excluded, "rows": rows, "answers": len(answers)}


def _answer(backend, key: str, question: dict, out_dir: Path, log: RunLog) -> str:
    item = f"answer:{key}:{question['id']}"
    try:
        reply = backend.ask(item, key, ANSWER_SYSTEM, question["question"])
    except HaltRun as exc:
        raise StopRun(item, str(exc)) from None
    _save(out_dir / "answers" / key / f"{question['id']}.txt", reply.text)
    if reply.truncated:
        raise StopRun(item, "the answer hit the token limit")
    if not reply.text.strip():
        raise StopRun(item, "the answer was empty")
    log.write(f"ANSWERED {item} words={len(reply.text.split())}")
    return reply.text.strip()


def _judge(backend, judge: str, other: str, order: str, question: dict, answers: dict, out_dir: Path, log: RunLog) -> dict:
    item = f"judge:{judge}:{question['id']}:{order}"
    shown_a, shown_b = slots(judge, other, order)
    user = judge_user(question["question"], answers[(shown_a, question["id"])], answers[(shown_b, question["id"])])
    try:
        reply = backend.ask(item, judge, JUDGE_SYSTEM, user)
    except HaltRun as exc:
        raise StopRun(item, str(exc)) from None
    _save(out_dir / "judgments" / judge / f"{question['id']}-{order}.txt", reply.text)
    if reply.truncated:
        raise StopRun(item, "the judge reply hit the token limit")
    try:
        winner = parse_winner(reply.text)
    except ReplyRefused as exc:
        raise StopRun(item, f"refused reply ({exc.code}): {exc.detail}") from None
    picked = identity(winner, judge, other, order)
    log.write(f"JUDGED {item} winner={winner} identity={picked}")
    return {
        "judge": judge, "other": other, "qid": question["id"], "order": order,
        "shown_a": shown_a, "shown_b": shown_b, "winner": winner, "identity": picked,
    }


def _save(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
