"""The request text for one set: a fixed system prompt, the five project lines and the page rules.

This public copy does not send it. The checks in checks.py and browser.py enforce the rules below, so each rule can be
read next to the check that tests it.
"""

from __future__ import annotations

from .sets import PortfolioSet

SYSTEM = (
    "You write one complete HTML file for a creator portfolio page. "
    "Reply with the HTML only: no code fence and no commentary."
)

RULES = (
    "Rules:\n"
    "- One HTML file with inline CSS and inline JavaScript. Start with <!doctype html> and include a non-empty <title>.\n"
    "- No external URLs at all: no http:// or https:// text, and no links, scripts, stylesheets, fonts or images from anywhere else. No images.\n"
    '- Show each project as <article class="card" data-tag="TAG"> with the name in an <h2>, the year, and the one-line result in a <p class="result">. Use each tag exactly as given.\n'
    '- Add a filter bar with one button for each tag plus an All button. Each button has data-filter="TAG", and All uses data-filter="all". Clicking a filter shows only the cards with that tag. All shows every card.\n'
    '- Clicking a card opens a lightbox: an element with id="lightbox" and role="dialog" that shows the name, year and result, with a button labelled Close. Escape and the Close button hide it.\n'
    "- The page must be readable at 390 px wide and at 1280 px wide.\n"
    "- Keep the whole file under 30000 bytes."
)


def build_messages(portfolio_set: PortfolioSet) -> list[dict]:
    lines = [f"- {p.name} | {p.year} | {p.result} | tag: {p.tag}" for p in portfolio_set.projects]
    user = (
        f"Creator theme: {portfolio_set.theme}. The five projects, one per line, as name | year | result | tag:\n"
        + "\n".join(lines)
        + "\n\n"
        + RULES
    )
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]
