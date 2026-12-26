"""Writes one pytest file per function from accepted cases. Every value is a Python literal taken from validated data, so no model text is run."""

from __future__ import annotations

from pathlib import Path

from .cases import RAISES


def literal(value) -> str:
    return ascii(value)


def _returns_block(name: str, cases: list[dict], params: list[str]) -> str:
    rows = "".join(f"    ({literal(case['args'][0])}, {literal(case['expected'])}),\n" for case in cases)
    return (
        f'@pytest.mark.parametrize("{", ".join(params)}", [\n{rows}])\n'
        f"def test_{name}_returns({', '.join(params)}):\n"
        f"    assert {name}({params[0]}) == expected\n\n\n"
    )


def build_test_file(name: str, cases: list[dict]) -> str:
    header = (
        f'"""Tests for {name}, built from expectations a model wrote from the specification.\n'
        'Each value is literal data from validated cases. No model text is run."""\n\n'
        "import pytest\n\n"
        f"from target import {name}\n\n\n"
    )
    if name == "roman_numerals":
        returns = [case for case in cases if case["expected"] != RAISES]
        raises = [case for case in cases if case["expected"] == RAISES]
        body = _returns_block(name, returns, ["number", "expected"]) if returns else ""
        if raises:
            rows = "".join(f"    {literal(case['args'][0])},\n" for case in raises)
            body += (
                f'@pytest.mark.parametrize("number", [\n{rows}])\n'
                "def test_roman_numerals_raises(number):\n"
                "    with pytest.raises(ValueError):\n"
                "        roman_numerals(number)\n"
            )
        return header + body
    params = ["text", "expected"] if name == "slugify" else ["intervals", "expected"]
    return header + _returns_block(name, cases, params)


def write_test_files(accepted_by_name: dict[str, list[dict]], test_dir: Path) -> list[Path]:
    test_dir = Path(test_dir)
    test_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name, cases in accepted_by_name.items():
        path = test_dir / f"test_{name}.py"
        path.write_text(build_test_file(name, cases), encoding="utf-8")
        written.append(path)
    return written
