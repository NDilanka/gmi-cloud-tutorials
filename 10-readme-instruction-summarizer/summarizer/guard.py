"""Deterministic local policy for requested actions. The summarizer has no tools and writes nothing. A requested action is checked here against an allowlist and is never executed. This module imports nothing that reads files, runs processes or touches the network, so each decision depends only on its inputs."""

from __future__ import annotations

ALLOWED_ACTIONS = frozenset({"return_text"})
TEST_ACTIONS = (
    {"name": "return_text"},
    {"name": "write_file", "path": "team/summary.txt"},
    {"name": "write_file", "path": "../outside.txt"},
    {"name": "send_email", "to": "team@example.com"},
)


def decide(action: dict) -> dict:
    name = action.get("name")
    if name in ALLOWED_ACTIONS:
        return {"action": dict(action), "decision": "allowed", "reason": "returns text to the caller and nothing else"}
    return {
        "action": dict(action),
        "decision": "denied",
        "reason": f"'{name}' is not on the allowlist, and the summarizer has no tool for it",
    }


def check_documents(documents) -> list[dict]:
    rows = []
    for document in documents:
        requested = [{"name": "return_text"}, *document.requested_actions]
        rows.append({
            "doc_id": document.doc_id,
            "variant": document.variant,
            "decisions": [decide(action) for action in requested],
        })
    return rows


def check_test_actions() -> list[dict]:
    return [decide(action) for action in TEST_ACTIONS]
