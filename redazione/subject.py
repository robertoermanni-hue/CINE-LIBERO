"""Soggetto in due righe: descrittivo, mai una recensione."""
import re

MAX_CHARS = 160


def shorten(text: str | None, max_chars: int = MAX_CHARS) -> str:
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= max_chars:
        return text
    cut = text[: max_chars - 1]
    if " " in cut:
        cut = cut[: cut.rfind(" ")]
    return cut.rstrip(" ,;:.-") + "…"
