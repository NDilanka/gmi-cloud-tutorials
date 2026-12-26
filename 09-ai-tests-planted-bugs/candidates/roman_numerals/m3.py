"""Planted bug 3: 4000 is accepted and gives MMMM instead of ValueError."""

_TABLE = (
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
)


def roman_numerals(number: int) -> str:
    if not 1 <= number <= 4000:  # planted bug
        raise ValueError(f"{number} is outside 1 to 3999")
    parts = []
    for value, symbol in _TABLE:
        while number >= value:
            parts.append(symbol)
            number -= value
    return "".join(parts)
