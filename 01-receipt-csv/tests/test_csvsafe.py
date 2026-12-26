"""CSV safety: formula neutralising, fixed money format, and the file round trip."""

import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from receipt_csv.csvsafe import HEADER, money, read_rows, row_for, safe_text, write_csv
from receipt_csv.validate import check_reply


def receipt(vendor="Test Cafe", amount="9.00", tax="0.00", total="9.00"):
    data = {
        "vendor": vendor,
        "date": "2026-12-01",
        "currency": "USD",
        "line_items": [{"description": "Item 1", "amount": amount}],
        "tax": tax,
        "total": total,
    }
    return check_reply(json.dumps(data))


class SafeTextTests(unittest.TestCase):
    def test_formula_triggers_get_an_apostrophe(self):
        for value in ["=1+1", "+SUM(A1:A3)", "-2+3", "@cmd", '=HYPERLINK("https://example.invalid","x")']:
            with self.subTest(value=value):
                self.assertEqual(safe_text(value), "'" + value)

    def test_leading_space_does_not_hide_a_trigger(self):
        self.assertEqual(safe_text("   =2+2"), "'=2+2")

    def test_whitespace_is_collapsed(self):
        self.assertEqual(safe_text("Lumen\nPrint\tShop\r"), "Lumen Print Shop")

    def test_plain_text_is_unchanged(self):
        self.assertEqual(safe_text("Maple & Oak Bakery"), "Maple & Oak Bakery")


class RowTests(unittest.TestCase):
    def test_money_has_two_decimals(self):
        self.assertEqual(money(Decimal("9")), "9.00")
        self.assertEqual(money(Decimal("-0.5")), "-0.50")

    def test_row_matches_header_order(self):
        row = row_for("receipt_01.png", receipt())
        self.assertEqual(len(row), len(HEADER))
        self.assertEqual(row, ["receipt_01.png", "Test Cafe", "2026-12-01", "USD", "1", "9.00", "0.00", "9.00"])

    def test_formula_vendor_is_escaped_in_the_row(self):
        self.assertEqual(row_for("receipt_09.png", receipt(vendor="=1+1 Cafe"))[1], "'=1+1 Cafe")


class FileTests(unittest.TestCase):
    def test_round_trip_keeps_commas_and_quotes(self):
        vendor = 'Bob "Bobby" Smith, Inc.'
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out" / "receipts.csv"
            count = write_csv(path, [row_for("receipt_01.png", receipt(vendor=vendor))])
            rows = read_rows(path)
            leftovers = list((Path(tmp) / "out").glob("*.tmp"))
        self.assertEqual(count, 1)
        self.assertEqual(rows[0]["vendor"], vendor)
        self.assertEqual(leftovers, [])

    def test_header_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "r.csv"
            write_csv(path, [])
            first_line = path.read_text(encoding="utf-8-sig").splitlines()[0]
        self.assertEqual(first_line, ",".join(HEADER))


if __name__ == "__main__":
    unittest.main()
