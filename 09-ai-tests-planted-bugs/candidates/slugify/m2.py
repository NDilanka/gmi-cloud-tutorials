"""Planted bug 2: each separator character becomes a hyphen, not each run of them."""

import re

_UPPER_TO_LOWER = {code: code + 32 for code in range(ord("A"), ord("Z") + 1)}


def slugify(text: str) -> str:
    lowered = text.translate(_UPPER_TO_LOWER)
    slug = re.sub(r"[^a-z0-9]", "-", lowered)  # planted bug
    return slug.strip("-")
