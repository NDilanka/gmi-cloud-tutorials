"""Turns the model's reply into test cases. The reply is data only: it is parsed as JSON, checked against a fixed shape for each function, and never run."""

from __future__ import annotations

import json

MIN_REPLY_CASES, MAX_REPLY_CASES = 4, 20
MIN_ACCEPTED = 4
RAISES = {"raises": "ValueError"}
DEFAULT_TEXT_RULE = "printable"
TEXT_RULES = {
    "printable": (lambda ch: ch.isprintable(), "text must use printable characters only"),
    "ascii": (lambda ch: 0x20 <= ord(ch) <= 0x7E, "text must use printable ASCII only"),
}


class ReplyRefused(RuntimeError):
    def __init__(self, code: str, detail: str) -> None:
        super().__init__(detail)
        self.code = code
        self.detail = detail


def parse_reply(text: str) -> list:
    body = text.strip()
    if body.startswith("```"):
        body = "\n".join(line for line in body.splitlines() if not line.strip().startswith("```"))
    start, end = body.find("{"), body.rfind("}")
    if start < 0 or end <= start:
        raise ReplyRefused("unparsed", "the reply held no JSON object")
    try:
        data = json.loads(body[start : end + 1])
    except ValueError:
        raise ReplyRefused("unparsed", "the reply JSON did not parse") from None
    if not isinstance(data, dict) or list(data) != ["cases"] or not isinstance(data["cases"], list):
        raise ReplyRefused("shape", 'the reply must hold only the key "cases", set to a list')
    count = len(data["cases"])
    if not MIN_REPLY_CASES <= count <= MAX_REPLY_CASES:
        raise ReplyRefused("count", f"{count} cases; expected {MIN_REPLY_CASES} to {MAX_REPLY_CASES}")
    return data["cases"]


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _text(value, limit: int, rule: str) -> str:
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f"text must be a string of at most {limit} characters")
    allowed, message = TEXT_RULES[rule]
    if not all(allowed(ch) for ch in value):
        raise ValueError(message)
    return value


def _pairs(value, *, ordered: bool) -> list:
    if not isinstance(value, list) or len(value) > 12:
        raise ValueError("intervals must be a list of at most 12 pairs")
    clean = []
    for pair in value:
        if not (isinstance(pair, list) and len(pair) == 2 and all(_is_int(x) and -1000 <= x <= 1000 for x in pair)):
            raise ValueError("each interval must be two integers from -1000 to 1000")
        if ordered and pair[0] > pair[1]:
            raise ValueError("each interval must have start <= end")
        clean.append([pair[0], pair[1]])
    return clean


def _slug_arg(value, rule):
    return _text(value, 60, rule)


def _slug_expected(value, rule):
    return _text(value, 80, rule)


def _interval_arg(value, rule):
    return _pairs(value, ordered=True)


def _interval_expected(value, rule):
    return _pairs(value, ordered=False)


def _roman_arg(value, rule):
    if not _is_int(value) or not -10000 <= value <= 10000:
        raise ValueError("number must be an integer from -10000 to 10000")
    return value


def _roman_expected(value, rule):
    if value == RAISES:
        return dict(RAISES)
    if isinstance(value, str) and 0 < len(value) <= 20 and set(value) <= set("IVXLCDM"):
        return value
    raise ValueError('expected must be a Roman numeral string or {"raises": "ValueError"}')


CHECKS = {
    "slugify": (_slug_arg, _slug_expected),
    "merge_intervals": (_interval_arg, _interval_expected),
    "roman_numerals": (_roman_arg, _roman_expected),
}


def _checked_rule(rule: str) -> str:
    if rule not in TEXT_RULES:
        raise ValueError(f"unknown text rule {rule!r}")
    return rule


def check_case(name: str, case, rule: str = DEFAULT_TEXT_RULE) -> dict:
    _checked_rule(rule)
    if not isinstance(case, dict) or set(case) != {"args", "expected"}:
        raise ValueError('a case must hold exactly the keys "args" and "expected"')
    args = case["args"]
    if not isinstance(args, list) or len(args) != 1:
        raise ValueError("args must be a list holding one value")
    arg_check, expected_check = CHECKS[name]
    return {"args": [arg_check(args[0], rule)], "expected": expected_check(case["expected"], rule)}


def validate_cases(name: str, raw_cases: list, rule: str = DEFAULT_TEXT_RULE) -> tuple[list, list]:
    _checked_rule(rule)
    accepted, rejected = [], []
    for index, case in enumerate(raw_cases, start=1):
        try:
            accepted.append(check_case(name, case, rule))
        except (ValueError, TypeError) as exc:
            rejected.append({"index": index, "reason": str(exc), "case": case})
    return accepted, rejected
