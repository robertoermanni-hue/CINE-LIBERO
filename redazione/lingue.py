"""Lingua dell'audio di ogni fonte, quando si può sapere o dedurre con buona sicurezza.

- JustWatch la dà per alcune piattaforme (Rakuten): già scritta in Source.audio.
- RaiPlay, Mediaset Infinity e La7 trasmettono in italiano (i film stranieri sono doppiati).
- Internet Archive e YouTube: la lingua letta dai metadati (Source.lang).
- Film di lingua originale italiana: audio italiano su qualunque piattaforma.
Se non si sa, resta vuota: l'app mostra la lingua originale del film.
"""
from __future__ import annotations

from .models import Title

ITALIAN_BROADCASTERS = {"raiplay", "mediaset", "la7"}


def fill_languages(titles: list[Title]) -> list[Title]:
    for t in titles:
        for s in t.sources:
            if s.audio:
                continue
            if s.platform in ITALIAN_BROADCASTERS or t.orig_lang == "it":
                s.audio = ["it"]
            elif s.lang and s.lang != "multi":
                s.audio = [s.lang]
    return titles
