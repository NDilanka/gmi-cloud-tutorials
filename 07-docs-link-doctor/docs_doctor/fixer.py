"""Applies accepted picks to a disposable copy of a docs folder and rescans the copy. The source folder is never written, and a target outside the disposable area is refused."""

from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from .checker import broken_links, load_texts
from .repair import build_changes, patch_for

ROOT = Path(__file__).resolve().parent.parent
DISPOSABLE_ROOT = ROOT / "out" / "disposable"


class RefusedTarget(ValueError):
    pass


def digest(root: Path) -> str:
    h = hashlib.sha256()
    root = Path(root)
    for path in sorted(p for p in root.rglob("*") if p.is_file()):
        h.update(path.relative_to(root).as_posix().encode("utf-8"))
        h.update(path.read_bytes())
    return h.hexdigest()


def propose(source: Path, picks: list[dict]) -> str:
    texts = load_texts(source)
    return patch_for(texts, build_changes(texts, picks))


def apply_picks(source: Path, target: Path, picks: list[dict], disposable_root: Path = DISPOSABLE_ROOT) -> dict:
    source = Path(source).resolve()
    target = Path(target).resolve()
    area = Path(disposable_root).resolve()
    if target == area or not target.is_relative_to(area):
        raise RefusedTarget(f"--apply writes only under the disposable area, not {target}")
    if target.is_relative_to(source) or source.is_relative_to(target):
        raise RefusedTarget("the target and the source must not overlap")
    before = digest(source)
    texts = load_texts(source)
    changes = build_changes(texts, picks)
    patch = patch_for(texts, changes)
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)
    for name, text in changes.items():
        (target / name).write_text(text, encoding="utf-8")
    if digest(source) != before:
        raise RuntimeError("the source folder changed during apply")
    return {
        "changed_files": sorted(changes),
        "patch": patch,
        "source_digest": before,
        "broken_after": [b.as_dict() for b in broken_links(target)],
    }
