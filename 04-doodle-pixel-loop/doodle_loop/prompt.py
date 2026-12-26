"""The request text the series sent with the doodle image for the suggestion step.

This public copy does not send it. The offline demo uses fixtures/replies/suggestion.json, which was written by hand, so
the renderer and the correction can be run and read without a model.
"""

from __future__ import annotations

SYSTEM = "You design a palette and bounded part moves for a pixel sprite from a simple line drawing. Reply with one JSON object only. No code fence, no commentary."
TEXT = (
    "The image is an original, simple line drawing of a watering can with legs and one sprout. "
    "Coordinates are on the 512 by 512 image, with the origin at the top left.\n\n"
    "Return JSON with exactly these keys:\n"
    '- "palette": 2 to 8 objects {"name": short colour name, "hex": "#RRGGBB"}. Entry 0 is the light background. Entry 1 is the ink for outlines.\n'
    '- "parts": objects {"name": one of can_body, handle, spout, sprout, leg_back, leg_front, "bbox": [x1, y1, x2, y2] around that part, "colour": index into palette}. Keep the boxes of different parts apart where you can.\n'
    '- "moves": for one walking step, objects {"part": a name from parts, "dx": integer, "dy": integer}, each between -6 and 6 pixels on a 64 by 64 grid. Move only leg_back and leg_front. Keep the body and the handle still.\n\n'
    "Keep the drawing readable at 64 by 64 pixels. Do not add parts that are not in the drawing."
)
