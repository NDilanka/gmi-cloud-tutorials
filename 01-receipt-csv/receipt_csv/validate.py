"""Checks one model reply before it can become a CSV row."""

from __future__ import annotations

import datetime as dt
import json
import math
import re
from dataclasses import dataclass
from decimal import Decimal

CENT = Decimal("0.01")
TOLERANCE = Decimal("0.01")
MAX_LINE_ITEMS = 50
MAX_VENDOR_CHARS = 80
MAX_DESCRIPTION_CHARS = 120
REPLY_FIELDS = frozenset({"vendor", "date", "currency", "line_items", "tax", "total"})
ITEM_FIELDS = frozenset({"description", "amount"})
_AMOUNT = re.compile(r"-?\d+(\.\d{1,2})?")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class ReceiptError(ValueError):
    """A reply that must not produce a row. code is bad_output, schema or total_mismatch."""

    def __init__(self, code: str, detail: str) -> None:
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail


@dataclass(frozen=True)
class LineItem:
    description: str
    amount: Decimal


@dataclass(frozen=True)
class Receipt:
    vendor: str
    date: str
    currency: str
    items: tuple[LineItem, ...]
    tax: Decimal
    total: Decimal

    @property
    def subtotal(self) -> Decimal:
        return sum((item.amount for item in self.items), Decimal("0.00"))


def parse_reply(text: str) -> Receipt:
    """Turn the model's text into a Receipt. Checks shape and types only, not the total."""
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ReceiptError("bad_output", f"not valid JSON (line {exc.lineno}, column {exc.colno})") from None
    if not isinstance(data, dict):
        raise ReceiptError("bad_output", "top-level value is not a JSON object")
    _check_fields(data, REPLY_FIELDS, "reply")
    currency = data["currency"]
    if currency != "USD":
        raise ReceiptError("schema", f'currency must be "USD", got {currency!r}')
    items = data["line_items"]
    if not isinstance(items, list) or not 1 <= len(items) <= MAX_LINE_ITEMS:
        raise ReceiptError("schema", f"line_items must be a list of 1 to {MAX_LINE_ITEMS} entries")
    return Receipt(
        vendor=_text(data["vendor"], "vendor", MAX_VENDOR_CHARS),
        date=_date(data["date"]),
        currency=currency,
        items=tuple(_line_item(entry, number) for number, entry in enumerate(items, start=1)),
        tax=_amount(data["tax"], "tax", non_negative=True),
        total=_amount(data["total"], "total", non_negative=True),
    )


def check_reply(text: str) -> Receipt:
    """Parse the reply, then require line items plus tax to equal the total within TOLERANCE."""
    receipt = parse_reply(text)
    expected = receipt.subtotal + receipt.tax
    gap = abs(receipt.total - expected)
    if gap > TOLERANCE:
        raise ReceiptError(
            "total_mismatch",
            f"line items + tax = {expected}, total = {receipt.total}, difference = {gap}",
        )
    return receipt


def _check_fields(data: dict, expected: frozenset[str], where: str) -> None:
    missing = sorted(expected - set(data))
    if missing:
        raise ReceiptError("schema", f"{where} is missing field {', '.join(repr(k) for k in missing)}")
    extra = sorted(set(data) - expected)
    if extra:
        raise ReceiptError("schema", f"{where} has unexpected field {', '.join(repr(k) for k in extra)}")


def _line_item(entry: object, number: int) -> LineItem:
    if not isinstance(entry, dict):
        raise ReceiptError("schema", f"line item {number} is not an object")
    _check_fields(entry, ITEM_FIELDS, f"line item {number}")
    return LineItem(
        description=_text(entry["description"], f"line item {number} description", MAX_DESCRIPTION_CHARS),
        amount=_amount(entry["amount"], f"line item {number} amount", non_negative=False),
    )


def _text(value: object, field: str, limit: int) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ReceiptError("schema", f"{field} must be a non-empty string")
    cleaned = value.strip()
    if len(cleaned) > limit:
        raise ReceiptError("schema", f"{field} is longer than {limit} characters")
    return cleaned


def _date(value: object) -> str:
    if not isinstance(value, str) or not _DATE.fullmatch(value):
        raise ReceiptError("schema", f"date must be YYYY-MM-DD, got {value!r}")
    try:
        dt.date.fromisoformat(value)
    except ValueError:
        raise ReceiptError("schema", f"date {value!r} is not a real calendar date") from None
    return value


def _amount(value: object, field: str, *, non_negative: bool) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ReceiptError("schema", f"{field} must be a number")
    if isinstance(value, float) and not math.isfinite(value):
        raise ReceiptError("schema", f"{field} must be a finite number")
    text = value.strip() if isinstance(value, str) else repr(value)
    if not _AMOUNT.fullmatch(text):
        raise ReceiptError("schema", f"{field} must have at most 2 decimal places, got {value!r}")
    amount = Decimal(text).quantize(CENT)
    if non_negative and amount < 0:
        raise ReceiptError("schema", f"{field} must not be negative")
    return amount
