"""Clean reference for slugify. Used only to check the generated tests."""

import re

_UPPER_TO_LOWER = {code: code + 32 for code in range(ord("A"), ord("Z") + 1)}


def slugify(text: str) -> str:
    lowered = text.translate(_UPPER_TO_LOWER)
    slug = re.sub(r"[^a-z0-9]+", "-", lowered)
    return slug.strip("-")
