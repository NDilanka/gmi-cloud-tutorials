# 01 Receipt CSV

Sponsored by GMI Cloud.

This example turns receipt photos into CSV rows. A model reads each receipt and returns one JSON object. The code writes a row only when the reply passes its checks. A reply that fails is logged with a reason and never reaches the CSV.

This folder runs offline. It reads saved replies, so it needs no API key and makes no network calls.

## What is real and what is not

- The six receipts in `fixtures/receipts` are synthetic. Vendors, dates, items and amounts are invented. The answer key is `fixtures/truth.json`.
- The replies in `fixtures/replies` were written from the answer key by `tools/make_fixtures.py`. The six-row check therefore shows that the checks and the CSV writing work. It does not show how accurate a model is.
- The original model runs from the series are historical. They are not reproduced here, and this folder makes no live calls.

## The prompt

The series sent these two messages with each receipt image. They are copied from `receipt_csv/backends.py` unchanged.

```text
System: You read one receipt image for a spreadsheet. Reply with one JSON object and nothing else: no code fence and no commentary.

User: Return exactly these keys: "vendor" (string), "date" (YYYY-MM-DD), "currency" (always "USD"), "line_items" (array of objects with "description" and "amount"), "tax" (number), "total" (number). Copy the printed amounts exactly. Do not add items that are not printed. Use 0 for tax if none is printed.
```

## The reply shape

A saved reply looks like `fixtures/replies/receipt_01.json`:

```json
{
  "vendor": "Kestrel Coffee Co.",
  "date": "2026-11-18",
  "currency": "USD",
  "line_items": [
    {"description": "Latte", "amount": 4.75},
    {"description": "Blueberry scone", "amount": 3.5},
    {"description": "Oat milk upcharge", "amount": 0.75}
  ],
  "tax": 0.72,
  "total": 9.72
}
```

## How the data flows

1. `run` lists the receipt images in `fixtures/receipts`, sorted by name.
2. `ReplayBackend` opens the saved reply with the same name. `receipt_01.png` pairs with `fixtures/replies/receipt_01.json`. In the series, this step was the model call.
3. `check_reply` in `receipt_csv/validate.py` parses the JSON. It rejects output that is not a JSON object (`bad_output`). It rejects a reply with a missing, extra or badly typed field, a currency other than USD, a date that is not a real calendar date, or more than two decimal places (`schema`). It then adds the line items and the tax. If that sum differs from the total by more than one cent, the reply is rejected (`total_mismatch`).
4. `receipt_csv/csvsafe.py` writes the accepted row. The subtotal is added up from the line items, not copied from the reply. Money has two decimals. Vendor text that starts with `=`, `+`, `-` or `@` gets an apostrophe in front, so a spreadsheet does not run it as a formula.
5. The CSV is written to a temporary file and then swapped in. A crashed run never leaves a half-written CSV.
6. `check` compares the CSV with the answer key. The pipeline never reads the key.
7. `reject-demo` sends the six saved bad replies through the same checks and logs each reason.

For example, `fixtures/bad_replies/01_total_mismatch.json` has line items plus tax of 16.20 and a total of 16.30. The difference of 0.10 is more than one cent, so the reply is rejected with `total_mismatch`.

## Run it offline

Use Windows PowerShell 7 and the Python launcher (`py -3`). This was tested with Python 3.14.3 on Windows 11. On other systems, use `python3` in place of `py -3`.

```powershell
.\demo.ps1
```

The demo runs the unit tests, replays the six receipts, checks the CSV, and runs the reject demo. Its output goes to `out/` and `logs/`, which are not part of the repository.

Or run the steps one at a time:

```powershell
py -3 -m unittest discover -s tests -t .
py -3 -m receipt_csv run --input fixtures\receipts --replies fixtures\replies --out out\receipts.csv --log logs\run.log
py -3 -m receipt_csv check --truth fixtures\truth.json --csv out\receipts.csv --log logs\check.log
py -3 -m receipt_csv reject-demo --dir fixtures\bad_replies --out out\bad_pass.csv --log logs\reject-demo.log
```

## What a clean run showed

- Unit tests: 40 ran, all passed.
- Replay: 6 accepted, 0 rejected, 6 CSV rows.
- Check: passed. All 6 totals, tax values and item counts match the answer key.
- Reject demo: 1 accepted, 5 rejected. The accepted reply is `05_formula_vendor.json`. It is accepted on purpose, so you can see the formula escaping: its vendor is written to the CSV as text with a leading apostrophe.

## Folder layout

- `receipt_csv/`: the pipeline, the checks, the CSV writer and the command line.
- `tests/`: offline unit tests. They refuse any request that does not go to loopback.
- `fixtures/`: synthetic receipts, their HTML pages, saved replies, bad replies and the answer key.
- `tools/make_fixtures.py`: rebuilds the fixtures. Its `--render` option needs Microsoft Edge to turn the HTML pages into PNG receipts.
- `demo.ps1`: the offline demo.

This public copy leaves out the live model client and its usage tracking from the series.
