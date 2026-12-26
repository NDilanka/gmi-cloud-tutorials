"""The request text for one thumbnail pair: a system message, and the text that lists the changed boxes.

This public copy does not send it. In the series run, the before and after images went with this text. It is kept so the
rules can be read next to the scoring in score.py.
"""

from __future__ import annotations

SYSTEM = (
    "You check a thumbnail revision for problems a viewer would see. "
    "Reply with JSON only, with no code fence and no commentary."
)
FLAG_TYPES = ("text_unreadable", "face_covered", "low_contrast", "other")


def build_text(boxes: list[list[int]]) -> str:
    box_lines = "\n".join(f"- [{x1}, {y1}, {x2}, {y2}]" for x1, y1, x2, y2 in boxes) or "- none"
    return (
        "Image 1 is the thumbnail before the revision. Image 2 is the thumbnail after it. Both are 1280 by 720 pixels.\n"
        "These changed areas, on image 2 as [x1, y1, x2, y2], are the only places where a change was measured:\n"
        f"{box_lines}\n\n"
        "Check for three kinds of problem: text too small to read at phone size, a badge or shape covering a face, "
        "and lower contrast between text and background. For each problem, return an object with "
        '"type" (text_unreadable, face_covered, low_contrast, or other), "box" ([x1, y1, x2, y2] on image 2), '
        'and "reason" (one short sentence). Reply with {"flags": [...]}, or {"flags": []} if nothing is at risk.'
    )
