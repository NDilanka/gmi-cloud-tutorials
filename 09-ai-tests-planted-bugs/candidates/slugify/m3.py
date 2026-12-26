"""Planted bug 3: underscores count as word characters, so they are not separators."""

import re

_UPPER_TO_LOWER = {code: code + 32 for code in range(ord("A"), ord("Z") + 1)}


def slugify(text: str) -> str:
    lowered = text.translate(_UPPER_TO_LOWER)
    slug = re.sub(r"[^a-z0-9_]+", "-", lowered)  # planted bug
    return slug.strip("-")
