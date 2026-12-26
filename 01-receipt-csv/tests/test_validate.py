"""Reply validator: total tolerance, bad output and schema rules."""

import copy
import json
import unittest
from decimal import Decimal

from receipt_csv.validate import ReceiptError, check_reply, parse_reply

BASE = {
    "vendor": "Lumen Print Shop",
    "date": "2026-11-25",
    "currency": "USD",
    "line_items": [
        {"description": "Poster print 18x24", "amount": 14.0},
        {"description": "Lamination", "amount": 3.0},
        {"description": "Loyalty discount", "amount": -2.0},
    ],
    "tax": 1.2,
    "total": 16.2,
}


def reply(mutate=None) -> str:
    data = copy.deepcopy(BASE)
    if mutate is not None:
        mutate(data)
    return json.dumps(data)


class AcceptedReplyTests(unittest.TestCase):
    def test_exact_total_is_accepted(self):
        receipt = check_reply(reply())
        self.assertEqual(receipt.total, Decimal("16.20"))
        self.assertEqual(receipt.subtotal, Decimal("15.00"))
        self.assertEqual(len(receipt.items), 3)

    def test_negative_discount_line_is_kept(self):
        self.assertEqual(check_reply(reply()).items[2].amount, Decimal("-2.00"))

    def test_one_cent_gap_is_within_tolerance(self):
        receipt = check_reply(reply(lambda d: d.update(total=16.21)))
        self.assertEqual(receipt.total, Decimal("16.21"))

    def test_amounts_may_be_strings(self):
        def strings(d):
            d["tax"] = "1.20"
            d["total"] = "16.20"
            d["line_items"][0]["amount"] = "14.00"

        self.assertEqual(check_reply(reply(strings)).subtotal, Decimal("15.00"))


class TotalCheckTests(unittest.TestCase):
    def test_two_cent_gap_is_rejected(self):
        with self.assertRaises(ReceiptError) as ctx:
            check_reply(reply(lambda d: d.update(total=16.22)))
        self.assertEqual(ctx.exception.code, "total_mismatch")

    def test_rejection_names_both_sums(self):
        with self.assertRaises(ReceiptError) as ctx:
            check_reply(reply(lambda d: d.update(total=16.30)))
        self.assertEqual(ctx.exception.code, "total_mismatch")
        self.assertIn("16.20", ctx.exception.detail)
        self.assertIn("16.30", ctx.exception.detail)
        self.assertIn("difference = 0.10", ctx.exception.detail)

    def test_wrong_tax_is_caught_by_the_total_check(self):
        with self.assertRaises(ReceiptError) as ctx:
            check_reply(reply(lambda d: d.update(tax=2.2)))
        self.assertEqual(ctx.exception.code, "total_mismatch")


class BadOutputTests(unittest.TestCase):
    def test_prose_is_bad_output(self):
        with self.assertRaises(ReceiptError) as ctx:
            parse_reply("Sure, here is the receipt.")
        self.assertEqual(ctx.exception.code, "bad_output")
        self.assertIn("not valid JSON", ctx.exception.detail)

    def test_top_level_list_is_bad_output(self):
        with self.assertRaises(ReceiptError) as ctx:
            parse_reply("[]")
        self.assertEqual(ctx.exception.code, "bad_output")

    def test_code_fence_is_bad_output(self):
        with self.assertRaises(ReceiptError) as ctx:
            parse_reply("```json\n" + reply() + "\n```")
        self.assertEqual(ctx.exception.code, "bad_output")


class SchemaTests(unittest.TestCase):
    def assert_schema(self, mutate, phrase):
        with self.assertRaises(ReceiptError) as ctx:
            check_reply(reply(mutate))
        self.assertEqual(ctx.exception.code, "schema")
        self.assertIn(phrase, ctx.exception.detail)

    def test_missing_tax(self):
        self.assert_schema(lambda d: d.pop("tax"), "missing field 'tax'")

    def test_unexpected_field(self):
        self.assert_schema(lambda d: d.update(notes="paid in cash"), "unexpected field 'notes'")

    def test_currency_must_be_usd(self):
        self.assert_schema(lambda d: d.update(currency="EUR"), 'currency must be "USD"')

    def test_date_format(self):
        self.assert_schema(lambda d: d.update(date="12/02/2026"), "date must be YYYY-MM-DD")

    def test_impossible_date(self):
        self.assert_schema(lambda d: d.update(date="2026-02-30"), "not a real calendar date")

    def test_three_decimal_amount(self):
        self.assert_schema(lambda d: d.update(tax="1.205"), "at most 2 decimal places")

    def test_boolean_amount(self):
        self.assert_schema(lambda d: d.update(tax=True), "tax must be a number")

    def test_nan_amount(self):
        self.assert_schema(lambda d: d.update(tax=float("nan")), "tax must be a finite number")

    def test_negative_total(self):
        self.assert_schema(lambda d: d.update(total=-1.0), "total must not be negative")

    def test_empty_line_items(self):
        self.assert_schema(lambda d: d.update(line_items=[]), "line_items must be a list")

    def test_line_item_not_an_object(self):
        self.assert_schema(lambda d: d.update(line_items=["Latte"]), "line item 1 is not an object")

    def test_vendor_too_long(self):
        self.assert_schema(lambda d: d.update(vendor="x" * 81), "longer than 80 characters")

    def test_blank_vendor(self):
        self.assert_schema(lambda d: d.update(vendor="   "), "vendor must be a non-empty string")


if __name__ == "__main__":
    unittest.main()
