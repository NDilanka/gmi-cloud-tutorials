"""The four fixed sets of five project lines. Every project is invented."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

SETS_FILE = Path(__file__).resolve().parent.parent / "inputs" / "sets.json"
PROJECTS_PER_SET = 5


@dataclass(frozen=True)
class Project:
    name: str
    year: int
    result: str
    tag: str


@dataclass(frozen=True)
class PortfolioSet:
    id: str
    theme: str
    projects: tuple[Project, ...]

    def tag_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for project in self.projects:
            counts[project.tag] = counts.get(project.tag, 0) + 1
        return counts


def load_sets(path: Path = SETS_FILE) -> list[PortfolioSet]:
    entries = json.loads(Path(path).read_text(encoding="utf-8"))
    sets = []
    for entry in entries:
        projects = tuple(
            Project(str(p["name"]), int(p["year"]), str(p["result"]), str(p["tag"])) for p in entry["projects"]
        )
        if len(projects) != PROJECTS_PER_SET:
            raise ValueError(f"{entry['id']} must have {PROJECTS_PER_SET} projects")
        sets.append(PortfolioSet(entry["id"], entry["theme"], projects))
    return sets


def get_set(set_id: str) -> PortfolioSet:
    for portfolio_set in load_sets():
        if portfolio_set.id == set_id:
            return portfolio_set
    raise KeyError(f"no set named {set_id}")
