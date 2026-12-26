"""Offline reference page: the same page contract the model is asked for, written by code. It is not model output."""

from __future__ import annotations

from html import escape

from .sets import PortfolioSet

CSS = """
:root { --ink: #1d1d1f; --muted: #5d6470; --paper: #f7f5f0; --accent: #1f6f5c; --card: #ffffff; --line: #e3ded3; }
* { box-sizing: border-box; }
[hidden] { display: none !important; }
body { margin: 0; font-family: system-ui, "Segoe UI", sans-serif; color: var(--ink); background: var(--paper); line-height: 1.5; }
main { max-width: 1100px; margin: 0 auto; padding: 24px 16px 48px; }
h1 { font-size: clamp(1.6rem, 4vw, 2.4rem); margin: 0 0 4px; }
.intro { color: var(--muted); margin: 0 0 20px; }
.filters { display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 20px; }
.filters button { border: 1px solid var(--line); background: #fff; color: var(--ink); padding: 8px 14px; border-radius: 999px; font: inherit; cursor: pointer; min-height: 40px; }
.filters button[aria-pressed="true"] { background: var(--accent); border-color: var(--accent); color: #fff; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(min(100%, 240px), 1fr)); gap: 16px; }
.card { background: var(--card); border: 1px solid var(--line); border-radius: 12px; padding: 16px; cursor: pointer; }
.card h2 { font-size: 1.1rem; margin: 0 0 4px; }
.meta { color: var(--muted); font-size: 0.9rem; margin: 0 0 8px; }
button:focus-visible, .card:focus-visible { outline: 3px solid #8fd1bf; outline-offset: 2px; }
#lightbox { position: fixed; inset: 0; background: rgba(20, 22, 26, 0.72); display: flex; align-items: center; justify-content: center; padding: 16px; }
.panel { background: #fff; border-radius: 14px; padding: 24px; max-width: 520px; width: 100%; }
.panel h2 { margin: 0 0 6px; }
.close { margin-top: 16px; border: 0; background: var(--accent); color: #fff; padding: 10px 18px; border-radius: 8px; font: inherit; cursor: pointer; min-height: 44px; }
"""

JS = """
(function () {
  var filterButtons = document.querySelectorAll('[data-filter]');
  var cards = document.querySelectorAll('.card');
  var box = document.getElementById('lightbox');
  var nameEl = document.getElementById('lb-name');
  var metaEl = document.getElementById('lb-meta');
  var resultEl = document.getElementById('lb-result');
  var closeButton = box.querySelector('.close');
  function setFilter(tag) {
    cards.forEach(function (card) {
      card.hidden = !(tag === 'all' || card.getAttribute('data-tag') === tag);
    });
    filterButtons.forEach(function (button) {
      button.setAttribute('aria-pressed', String(button.getAttribute('data-filter') === tag));
    });
  }
  function openCard(card) {
    nameEl.textContent = card.querySelector('h2').textContent;
    metaEl.textContent = card.querySelector('.meta').textContent;
    resultEl.textContent = card.querySelector('.result').textContent;
    box.hidden = false;
    closeButton.focus();
  }
  function closeBox() { box.hidden = true; }
  filterButtons.forEach(function (button) {
    button.addEventListener('click', function () { setFilter(button.getAttribute('data-filter')); });
  });
  cards.forEach(function (card) {
    card.addEventListener('click', function () { openCard(card); });
    card.addEventListener('keydown', function (event) { if (event.key === 'Enter') openCard(card); });
  });
  closeButton.addEventListener('click', closeBox);
  box.addEventListener('click', function (event) { if (event.target === box) closeBox(); });
  document.addEventListener('keydown', function (event) { if (event.key === 'Escape') closeBox(); });
})();
"""


def render(portfolio_set: PortfolioSet) -> str:
    tags = sorted(portfolio_set.tag_counts())
    filters = ['<button type="button" data-filter="all" aria-pressed="true">All</button>']
    filters += [
        f'<button type="button" data-filter="{escape(tag)}" aria-pressed="false">{escape(tag.capitalize())}</button>'
        for tag in tags
    ]
    cards = [
        f'<article class="card" data-tag="{escape(p.tag)}" tabindex="0">'
        f"<h2>{escape(p.name)}</h2>"
        f'<p class="meta">{p.year} &middot; {escape(p.tag)}</p>'
        f'<p class="result">{escape(p.result)}</p></article>'
        for p in portfolio_set.projects
    ]
    return (
        "<!doctype html>\n"
        '<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>Creator portfolio, {escape(portfolio_set.theme)}</title>\n"
        f"<style>{CSS}</style>\n</head>\n<body>\n<main>\n"
        "<h1>Portfolio</h1>\n"
        f'<p class="intro">{escape(portfolio_set.theme)} &middot; five projects</p>\n'
        f'<nav class="filters" aria-label="Filter projects">{"".join(filters)}</nav>\n'
        f'<section class="grid">{"".join(cards)}</section>\n'
        "</main>\n"
        '<div id="lightbox" role="dialog" aria-modal="true" aria-labelledby="lb-name" hidden>'
        '<div class="panel"><h2 id="lb-name"></h2><p class="meta" id="lb-meta"></p>'
        '<p id="lb-result"></p><button type="button" class="close">Close</button></div></div>\n'
        f"<script>{JS}</script>\n</body>\n</html>\n"
    )
