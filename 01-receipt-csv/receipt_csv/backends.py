"""Where a receipt's model reply comes from. This public copy reads saved replies only and makes no network calls."""

from __future__ import annotations

from pathlib import Path

SYSTEM_PROMPT = (
    "You read one receipt image for a spreadsheet. Reply with one JSON object and nothing else: "
    "no code fence and no commentary."
)
USER_PROMPT = (
    'Return exactly these keys: "vendor" (string), "date" (YYYY-MM-DD), "currency" (always "USD"), '
    '"line_items" (array of objects with "description" and "amount"), "tax" (number), "total" (number). '
    "Copy the printed amounts exactly. Do not add items that are not printed. "
    "Use 0 for tax if none is printed."
)


class BackendError(RuntimeError):
    """One receipt got no usable reply. The run goes on to the next receipt."""


class BudgetExceeded(BackendError):
    """A limit stopped the run before the next receipt. The run stops."""


class HaltRun(BackendError):
    """The run must stop at once."""


class SkipReceipt(BackendError):
    """This receipt is not taken again in this run. The run goes on."""


class ReplayBackend:
    """Reads the saved reply named after each image (receipt_01.png -> receipt_01.json). No network."""

    name = "replay"

    def __init__(self, reply_dir: Path) -> None:
        self.reply_dir = Path(reply_dir)

    def extract(self, image: Path) -> str:
        reply = self.reply_dir / (Path(image).stem + ".json")
        if not reply.is_file():
            raise BackendError(f"no saved reply named {reply.name}")
        return reply.read_text(encoding="utf-8")
