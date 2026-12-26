"""The three specifications the model sees. Nothing else reaches the model: no reference code, no mutants, no test harness."""

from __future__ import annotations

SPECS = {
    "slugify": {
        "signature": "slugify(text: str) -> str",
        "text": (
            "Write slugify(text: str) -> str. Steps, in order: change each uppercase ASCII letter A to Z into its lowercase "
            "letter, and leave every other character as it is. Then replace each run of one or more characters that is not "
            "a lowercase ASCII letter a to z or a digit 0 to 9 with a single hyphen. Then remove hyphens at the start and at "
            "the end. If nothing is left, return an empty string. "
            "Examples: 'Hello, World!' gives 'hello-world'. '  --A__b--  ' gives 'a-b'. '!!!' gives ''."
        ),
    },
    "merge_intervals": {
        "signature": "merge_intervals(intervals: list[list[int]]) -> list[list[int]]",
        "text": (
            "Write merge_intervals(intervals) -> list. intervals is a list of [start, end] pairs of integers, each with "
            "start <= end. Return a new list of merged [start, end] pairs, sorted by start. Two intervals merge when they "
            "overlap or touch: [1, 2] and [2, 5] merge into [1, 5], while [1, 2] and [3, 4] stay apart. An interval that "
            "lies inside another does not shorten it. The input list must not change. An empty input returns an empty list. "
            "Examples: [[1, 3], [2, 6], [8, 10]] gives [[1, 6], [8, 10]]. [[5, 7], [1, 2]] gives [[1, 2], [5, 7]]. "
            "[[1, 10], [2, 3]] gives [[1, 10]]."
        ),
    },
    "roman_numerals": {
        "signature": "roman_numerals(number: int) -> str",
        "text": (
            "Write roman_numerals(number: int) -> str. Return the uppercase Roman numeral for an integer from 1 to 3999, "
            "using the subtractive forms IV, IX, XL, XC, CD and CM. For any integer outside 1 to 3999, raise ValueError. "
            "Examples: 1 gives 'I'. 4 gives 'IV'. 1994 gives 'MCMXCIV'. 3999 gives 'MMMCMXCIX'. 0 raises ValueError."
        ),
    },
}

SYSTEM_PROMPT = (
    "You write expected values for unit tests from a specification. Reply with one JSON object and nothing else: "
    "no code, no prose, no code fence. The object has one key, \"cases\", holding a list of 6 to 12 objects. "
    "Each object has two keys. \"args\" is the list of positional arguments, each a JSON value. \"expected\" is the value "
    "the function must return, as a JSON value, or the object {\"raises\": \"ValueError\"} when it must raise ValueError. "
    "Cover typical inputs, edge cases and the invalid inputs the specification names. Use only the specification below."
)


def user_prompt(name: str) -> str:
    spec = SPECS[name]
    return f"Specification for {spec['signature']}:\n{spec['text']}"
