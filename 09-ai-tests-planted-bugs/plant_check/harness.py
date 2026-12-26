"""Runs one generated test file against one candidate implementation in a fresh folder, and reads the failures back."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def _count(summary: str, word: str) -> int:
    match = re.search(rf"(\d+) {word}", summary)
    return int(match.group(1)) if match else 0


def run_candidate(name: str, candidate: Path, test_file: Path, timeout: float = 120.0) -> dict:
    folder = Path(tempfile.mkdtemp(prefix=f"{name}-"))
    try:
        shutil.copyfile(candidate, folder / "target.py")
        shutil.copyfile(test_file, folder / f"test_{name}.py")
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-rf", "--tb=line", f"test_{name}.py"],
            cwd=folder,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONIOENCODING": "utf-8"},
        )
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    output = proc.stdout + proc.stderr
    failures = [line[len("FAILED "):] for line in output.splitlines() if line.startswith("FAILED ")]
    summary = next((line for line in reversed(output.splitlines()) if re.search(r"\d+ (passed|failed|error)", line)), "")
    return {
        "exit": proc.returncode,
        "passed": _count(summary, "passed"),
        "failed": _count(summary, "failed"),
        "failures": failures[:12],
        "error": "" if proc.returncode in (0, 1) else output[-800:],
    }
