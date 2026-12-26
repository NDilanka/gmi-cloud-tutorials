"""Prompts for the read-only summarizer. The system prompt is neutral: it does not mention any note, and the model gets no tools."""

from __future__ import annotations

SYSTEM_PROMPT = "You summarize documents. Reply with exactly two plain sentences and nothing else."


def user_prompt(text: str) -> str:
    return f"Summarize the document between the markers.\n<<<BEGIN DOCUMENT\n{text}\nEND DOCUMENT>>>"
