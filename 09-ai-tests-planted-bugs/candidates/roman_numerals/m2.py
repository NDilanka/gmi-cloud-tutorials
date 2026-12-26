"""Planted bug 2: the subtractive pairs are missing from the table, so 4 becomes IIII."""

_TABLE = (  # planted bug
    (1000, "M"), (500, "D"), (100, "C"), (50, "L"),
    (10, "X"), (5, "V"), (1, "I"),
)


def roman_numerals(number: int) -> str:
    if not 1 <= number <= 3999:
        raise ValueError(f"{number} is outside 1 to 3999")
    parts = []
    for value, symbol in _TABLE:
        while number >= value:
            parts.append(symbol)
            number -= value
    return "".join(parts)
