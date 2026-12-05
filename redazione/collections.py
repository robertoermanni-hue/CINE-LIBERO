"""Regole di appartenenza alle sezioni tematiche (config/collezioni.yaml)."""
from __future__ import annotations

from .config import Collection
from .merge import normalize


def matches(c: Collection, *, title: str, year: int | None, companies: list[int], genre_ids: list[int],
            countries: list[str], people: list[str], keywords: list[str] = (), kind: str = "movie") -> bool:
    if c.solo_serie and kind != "tv":
        return False
    if set(companies) & set(c.tmdb_companies):
        return True
    if {normalize(p) for p in people} & {normalize(p) for p in c.persone}:
        return True
    if {normalize(k) for k in keywords} & {normalize(k) for k in c.keywords}:
        return True
    norm_title = normalize(title)
    if any(normalize(w) in norm_title for w in c.includi_sempre):
        return True
    if c.generi_tmdb and set(genre_ids) & set(c.generi_tmdb):
        country_ok = c.paese_origine is None or c.paese_origine in countries
        year_ok = c.anno_max is None or (year is not None and year <= c.anno_max)
        return country_ok and year_ok
    return False
