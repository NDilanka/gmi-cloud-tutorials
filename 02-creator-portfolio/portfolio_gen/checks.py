"""Checks on one generated page. Static checks read the file; browser checks render it at two widths.

Each check returns (name, passed, detail). A page passes when every check passes; the first failing check is reported.
"""

from __future__ import annotations

import re
from pathlib import Path

from .browser import BROWSER_CHECKS, check_browser
from .sets import PortfolioSet

MAX_BYTES = 40000
STATIC_CHECKS = ("one_file", "under_40_kb", "no_external_urls", "has_title")
ALL_CHECKS = STATIC_CHECKS + BROWSER_CHECKS
EXTERNAL_RE = re.compile(r'https?:|@import|\b(?:src|href)\s*=\s*(?![\"\']?#)', re.IGNORECASE)
TITLE_RE = re.compile(r"<title[^>]*>(.*?)</title>", re.IGNORECASE | re.DOTALL)


def check_static(html: str, size_bytes: int) -> list[tuple[str, bool, str]]:
    text = html.strip()
    lowered = text.lower()
    one_file = lowered.startswith("<!doctype html") and lowered.endswith("</html>") and "```" not in text
    matches = [m.group(0) for m in EXTERNAL_RE.finditer(text)]
    title = TITLE_RE.search(text)
    title_text = " ".join(title.group(1).split())[:60] if title else ""
    return [
        (
            "one_file",
            one_file,
            "one HTML document"
            if one_file
            else "not one bare HTML document (needs <!doctype html> first, </html> last, no code fence)",
        ),
        ("under_40_kb", size_bytes < MAX_BYTES, f"{size_bytes} bytes (limit: under {MAX_BYTES})"),
        ("no_external_urls", not matches, "none" if not matches else "found " + ", ".join(matches[:3])),
        ("has_title", bool(title_text), f"title: {title_text}" if title_text else "missing or empty title"),
    ]


def full_report(html_path: Path, portfolio_set: PortfolioSet, shots_dir: Path | None = None) -> dict:
    raw = Path(html_path).read_bytes()
    html = raw.decode("utf-8", errors="replace")
    results = check_static(html, len(raw)) + check_browser(Path(html_path), portfolio_set, shots_dir=shots_dir)
    failed = [name for name, passed, _ in results if not passed]
    return {
        "set": portfolio_set.id,
        "page": Path(html_path).name,
        "passed": not failed,
        "first_failure": failed[0] if failed else None,
        "checks": [{"name": name, "passed": passed, "detail": detail} for name, passed, detail in results],
    }
