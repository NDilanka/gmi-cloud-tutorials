"""Finds Markdown links whose targets are not in a docs folder, and lists the candidate files each one could mean. Candidates come only from files in that folder."""

from __future__ import annotations

import difflib
import posixpath
import re
from dataclasses import dataclass
from pathlib import Path

LINK = re.compile(r"\[([^\]]*)\]\(([^)\s]+)\)")
SCHEME = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")
SIMILAR = 0.6


@dataclass(frozen=True)
class Broken:
    source: str
    text: str
    target: str
    line: str
    resolved: str
    candidates: tuple[tuple[str, str], ...]

    @property
    def item(self) -> str:
        return f"{self.source}::{self.target}"

    def as_dict(self) -> dict:
        return {
            "item": self.item,
            "source": self.source,
            "text": self.text,
            "target": self.target,
            "line": self.line,
            "resolved": self.resolved,
            "candidates": [{"path": path, "title": title} for path, title in self.candidates],
        }


def markdown_files(root: Path) -> list[str]:
    return sorted(p.relative_to(root).as_posix() for p in Path(root).rglob("*.md") if p.is_file())


def load_texts(root: Path) -> dict[str, str]:
    return {name: (Path(root) / name).read_text(encoding="utf-8") for name in markdown_files(root)}


def resolve(source: str, target: str) -> str:
    path = target.split("#", 1)[0]
    return posixpath.normpath(posixpath.join(posixpath.dirname(source), path))


def _title(text: str, fallback: str) -> str:
    for line in text.splitlines():
        if line.startswith("# "):
            return line[2:].strip()
    return fallback


def _stem(path: str) -> str:
    return posixpath.splitext(posixpath.basename(path))[0].lower()


def _similar(target_stem: str, other_stem: str) -> bool:
    if not target_stem or not other_stem:
        return False
    if target_stem in other_stem or other_stem in target_stem:
        return True
    return difflib.SequenceMatcher(None, target_stem, other_stem).ratio() >= SIMILAR


def broken_links(root: Path) -> list[Broken]:
    texts = load_texts(root)
    names = sorted(texts)
    found: list[Broken] = []
    seen: set[tuple[str, str]] = set()
    for source in names:
        for line in texts[source].splitlines():
            for match in LINK.finditer(line):
                text, target = match.group(1), match.group(2)
                if SCHEME.match(target) or target.startswith("#"):
                    continue
                if (source, target) in seen:
                    continue
                seen.add((source, target))
                resolved = resolve(source, target)
                if (Path(root) / resolved).is_file():
                    continue
                stem = _stem(resolved)
                candidates = tuple(
                    (name, _title(texts[name], _stem(name)))
                    for name in names
                    if name not in (source, resolved) and _similar(stem, _stem(name))
                )
                found.append(Broken(source, text, target, line.strip(), resolved, candidates))
    return found
