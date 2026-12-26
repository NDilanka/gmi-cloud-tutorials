# 02 Creator Portfolio

Sponsored by GMI Cloud.

This example builds a one-file creator portfolio page from five project lines, then checks the page. The request asks a model to write the HTML. A page counts only when it passes static checks and browser checks. This folder runs those checks offline on a reference page that code writes, so you can see every check without a model.

This folder runs offline. It makes no model calls and needs no API key.

## What is real and what is not

- The projects in `inputs/sets.json` are invented. There are four sets of five projects, one per creator theme: Designer, Developer, Musician and Writer.
- `build` writes a reference page with code (`portfolio_gen/reference.py`). It is not model output. It meets the page contract the model is asked for, so the checks can run without a model.
- The original model runs from the series are historical. They are not reproduced here, and this public copy makes no live calls.

## The prompt

The series sent these two parts to the model for each set. They are copied from `portfolio_gen/prompt.py`. The five project lines go between the theme and the rules, one per line as `name | year | result | tag`.

System message:

```text
You write one complete HTML file for a creator portfolio page. Reply with the HTML only: no code fence and no commentary.
```

Rules, sent after the five lines:

```text
- One HTML file with inline CSS and inline JavaScript. Start with <!doctype html> and include a non-empty <title>.
- No external URLs at all: no http:// or https:// text, and no links, scripts, stylesheets, fonts or images from anywhere else. No images.
- Show each project as <article class="card" data-tag="TAG"> with the name in an <h2>, the year, and the one-line result in a <p class="result">. Use each tag exactly as given.
- Add a filter bar with one button for each tag plus an All button. Each button has data-filter="TAG", and All uses data-filter="all". Clicking a filter shows only the cards with that tag. All shows every card.
- Clicking a card opens a lightbox: an element with id="lightbox" and role="dialog" that shows the name, year and result, with a button labelled Close. Escape and the Close button hide it.
- The page must be readable at 390 px wide and at 1280 px wide.
- Keep the whole file under 30000 bytes.
```

## Which check tests which rule

| Rule | Check | Where |
| --- | --- | --- |
| One HTML file, starts with `<!doctype html>` | `one_file` | `portfolio_gen/checks.py` |
| Non-empty `<title>` | `has_title` | `portfolio_gen/checks.py` |
| No external URLs, scripts, stylesheets or images | `no_external_urls` (text), `no_external_requests` (browser) | `checks.py`, `browser.py` |
| Under 30000 bytes | `under_40_kb` | `checks.py` |
| Each filter shows its tag's cards, and All shows all | `right_filter_counts` | `browser.py` |
| Lightbox opens on a card click, closes on Escape and on Close | `lightbox_opens_and_closes` | `browser.py` |
| No script errors | `zero_console_errors` | `browser.py` |

Two gaps are stated plainly. The size check allows 40000 bytes, so it is looser than the 30000 bytes the prompt asks for. And the "readable at 390 px and 1280 px" rule is not measured as readability. The browser checks render both widths and test the filters, the lightbox and the console at each one.

## How the data flows

1. `inputs/sets.json` holds the four sets. `sets.py` loads them and refuses any set that does not have exactly five projects.
2. `prompt.py` builds the request for one set. In this public copy nothing sends it. It is shown so you can read the rules next to the checks.
3. `reference.py` writes a page for the set with code. `build` saves it as `out/reference/set_01.html`.
4. `check` runs the static checks in `checks.py` on the file: one bare HTML document, under 40000 bytes, no outside URLs and a title.
5. `browser.py` opens the page in Microsoft Edge at 390 by 844 and at 1280 by 800. It blocks and records every request except the local file. It clicks each filter, counts the visible cards, opens and closes the lightbox, and counts console errors. Screenshots go to `out/reference/shots/`.
6. `check` writes a JSON report. It exits with 0 when every check passes and 1 when one fails.

The page is treated as untrusted. Browser requests are blocked, and the browser is started with host names that cannot resolve.

A passing report looks like this (`set_01`, trimmed):

```json
{
  "set": "set_01",
  "passed": true,
  "first_failure": null,
  "checks": [
    {"name": "one_file", "passed": true, "detail": "one HTML document"},
    {"name": "under_40_kb", "passed": true, "detail": "5508 bytes (limit: under 40000)"},
    {"name": "right_filter_counts", "passed": true, "detail": "every filter shows the expected count at both widths"}
  ]
}
```

## Run it offline

You need Windows with PowerShell 7, Python 3 with the `playwright` package (`py -3 -m pip install playwright`), and Microsoft Edge installed. The browser checks use the Edge already on the machine. This was tested with Python 3.14.3 on Windows 11. On other systems, use `python3` in place of `py -3`, and the browser checks need a Chromium-based Edge.

```powershell
.\demo.ps1
```

The demo runs the unit tests, builds the four reference pages, and checks each one. Most of the time goes to the browser tests, which took about 140 seconds in the clean run.

Or run one set by hand:

```powershell
py -3 -m unittest discover -s tests -t . -v
py -3 -m portfolio_gen build --set set_01 --out out\reference\set_01.html
py -3 -m portfolio_gen check --set set_01 --html out\reference\set_01.html --shots out\reference\shots --report out\reference\set_01.report.json
```

## What a clean run showed

- Unit tests: 17 ran, all passed. Six of them are browser tests in Microsoft Edge.
- Reference pages: `set_01` to `set_04` each passed every check, with no first failure. Each page is about 5.4 to 5.5 KB.
- The tests also feed the checks broken pages. A card with the wrong tag fails the filter count. A script from another host fails the request check. An uncaught error fails the console check. A page without a lightbox fails the lightbox check.

## What the checks do not cover

- Whether the words are good, or whether the design looks good.
- How a model answers. This folder makes no model calls.
- Readability beyond the filter, lightbox and console checks above.

## Folder layout

- `portfolio_gen/`: the sets, the prompt text, the reference page builder, the checks, the browser checks and the command line.
- `inputs/sets.json`: four sets of five invented projects.
- `tests/`: 17 offline tests for the static checks, the sets and the browser checks. They refuse any request that does not go to loopback.
- `demo.ps1`: the offline demo.

This public copy leaves out the live model client, its usage tracking and the commands that used them from the series.
