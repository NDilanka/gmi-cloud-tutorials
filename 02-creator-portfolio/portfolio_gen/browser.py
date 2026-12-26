"""Browser checks on one page: console errors, filter counts, the lightbox, and outside requests.

The page is treated as untrusted. Every request except the local file is blocked and recorded, and Edge is started with
host names unresolvable as a second block.
"""

from __future__ import annotations

import re
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

from .sets import PortfolioSet

BROWSER_CHECKS = ("zero_console_errors", "right_filter_counts", "lightbox_opens_and_closes", "no_external_requests")
WIDTHS = (("mobile_390", 390, 844), ("desktop_1280", 1280, 800))
LAUNCH_ARGS = ["--host-resolver-rules=MAP * ~NOTFOUND"]
LOCAL_SCHEMES = ("file:", "data:", "blob:")
WAIT_MS = 2000


def check_browser(html_path: Path, portfolio_set: PortfolioSet, shots_dir: Path | None = None) -> list[tuple[str, bool, str]]:
    expected = portfolio_set.tag_counts()
    total = len(portfolio_set.projects)
    errors: list[str] = []
    outside: list[str] = []
    filters: list[str] = []
    lightbox: list[str] = []
    url = Path(html_path).resolve().as_uri()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="msedge", headless=True, args=LAUNCH_ARGS)
        try:
            for label, width, height in WIDTHS:
                context = browser.new_context(viewport={"width": width, "height": height})
                page = context.new_page()
                page.on(
                    "console",
                    lambda msg, label=label: errors.append(f"{label}: {msg.text[:160]}") if msg.type == "error" else None,
                )
                page.on("pageerror", lambda exc, label=label: errors.append(f"{label}: uncaught {str(exc)[:160]}"))
                page.route("**/*", _blocker(label, outside))
                page.goto(url, wait_until="load", timeout=15000)
                _shot(page, shots_dir, portfolio_set.id, label, "grid")
                _check_filters(page, label, expected, total, filters, shots_dir, portfolio_set.id)
                _check_lightbox(page, label, lightbox, shots_dir, portfolio_set.id)
                context.close()
        finally:
            browser.close()
    return [
        ("zero_console_errors", not errors, _join(errors, "none")),
        ("right_filter_counts", not filters, _join(filters, "every filter shows the expected count at both widths")),
        (
            "lightbox_opens_and_closes",
            not lightbox,
            _join(lightbox, "opens on a card click, closes on Escape and on Close, at both widths"),
        ),
        ("no_external_requests", not outside, _join(outside, "none")),
    ]


def _join(items: list[str], ok_detail: str) -> str:
    return "; ".join(items[:4]) if items else ok_detail


def _blocker(label: str, outside: list[str]):
    def handle(route):
        if route.request.url.startswith(LOCAL_SCHEMES):
            route.continue_()
        else:
            outside.append(f"{label}: {route.request.url[:120]}")
            route.abort()

    return handle


def _shot(page, shots_dir: Path | None, set_id: str, label: str, state: str) -> None:
    if shots_dir is None:
        return
    folder = Path(shots_dir)
    folder.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=str(folder / f"{set_id}-{label}-{state}.png"))


def _check_filters(page, label, expected, total, problems, shots_dir, set_id) -> None:
    cards = page.locator(".card")
    if cards.count() != total:
        problems.append(f"{label}: {cards.count()} cards, expected {total}")
    buttons = page.locator("[data-filter]")
    if buttons.count() == 0:
        problems.append(f"{label}: no filter buttons")
        return
    shot_taken = False
    for index in range(buttons.count()):
        button = buttons.nth(index)
        tag = button.get_attribute("data-filter") or ""
        if tag != "all" and tag not in expected:
            problems.append(f"{label}: filter '{tag}' is not a tag in the set")
            continue
        try:
            button.click(timeout=WAIT_MS)
        except PlaywrightError:
            problems.append(f"{label}: filter '{tag}' could not be clicked")
            continue
        shown = page.locator(".card:visible").count()
        want = total if tag == "all" else expected[tag]
        if shown != want:
            problems.append(f"{label}: filter '{tag}' shows {shown}, expected {want}")
        if tag != "all" and not shot_taken:
            _shot(page, shots_dir, set_id, label, "filtered")
            shot_taken = True
    try:
        all_button = page.locator("[data-filter='all']")
        if all_button.count():
            all_button.first.click(timeout=WAIT_MS)
    except PlaywrightError:
        pass


def _check_lightbox(page, label, problems, shots_dir, set_id) -> None:
    cards = page.locator(".card")
    box = page.locator("#lightbox")
    if cards.count() == 0:
        problems.append(f"{label}: no card to open")
        return
    try:
        all_button = page.locator("[data-filter='all']")
        if all_button.count():
            all_button.first.click(timeout=WAIT_MS)
        cards.first.click(timeout=WAIT_MS)
        box.wait_for(state="visible", timeout=WAIT_MS)
    except PlaywrightError:
        problems.append(f"{label}: a card click did not open the lightbox")
        return
    _shot(page, shots_dir, set_id, label, "lightbox")
    page.keyboard.press("Escape")
    if not _wait_hidden(box):
        problems.append(f"{label}: Escape did not close the lightbox")
        return
    try:
        cards.first.click(timeout=WAIT_MS)
        box.wait_for(state="visible", timeout=WAIT_MS)
    except PlaywrightError:
        problems.append(f"{label}: the lightbox did not open a second time")
        return
    close = box.locator("button", has_text=re.compile(r"^\s*close\s*$", re.IGNORECASE))
    if close.count() == 0:
        problems.append(f"{label}: lightbox has no button whose visible text is Close")
        return
    try:
        close.first.click(timeout=WAIT_MS)
    except PlaywrightError:
        problems.append(f"{label}: the Close button could not be clicked")
        return
    if not _wait_hidden(box):
        problems.append(f"{label}: Close did not close the lightbox")


def _wait_hidden(box) -> bool:
    try:
        box.wait_for(state="hidden", timeout=WAIT_MS)
        return True
    except PlaywrightError:
        return False
