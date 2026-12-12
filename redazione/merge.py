"""Fusione dei doppioni tra fonti e ordinamento delle liste."""
from __future__ import annotations

import re
import unicodedata

from .models import Title

ARTICLES = {"the", "a", "an", "il", "lo", "la", "i", "gli", "le", "un", "una", "uno",
            "l", "le", "les", "der", "die", "das", "el", "los", "las"}
YEAR_TOLERANCE = 1


def normalize(text: str | None) -> str:
    text = unicodedata.normalize("NFKD", text or "")
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    words = re.sub(r"[^a-z0-9]+", " ", text).split()
    while words and words[0] in ARTICLES:
        words.pop(0)
    while words and words[-1] in ARTICLES:
        words.pop()
    return " ".join(words)


def _keys(t: Title) -> set[str]:
    return {k for k in (normalize(t.title), normalize(t.original_title)) if k}


def _same(a: Title, b: Title) -> bool:
    if a.year is None or b.year is None or abs(a.year - b.year) > YEAR_TOLERANCE:
        return False
    return bool(_keys(a) & _keys(b))


def _absorb(keep: Title, other: Title) -> None:
    seen = {(s.platform, s.url) for s in keep.sources}
    for s in other.sources:
        if (s.platform, s.url) not in seen:
            keep.sources.append(s)
            seen.add((s.platform, s.url))
    if not keep.subject.strip() and other.subject.strip():
        keep.subject, keep.subject_source = other.subject, other.subject_source
    for field in ("directors", "cast", "countries", "genres"):
        if not getattr(keep, field):
            setattr(keep, field, list(getattr(other, field)))
    keep.runtime_min = keep.runtime_min or other.runtime_min
    keep.collections = list(dict.fromkeys([*keep.collections, *other.collections]))
    keep.episodes = keep.episodes or other.episodes
    keep.orig_lang = keep.orig_lang or other.orig_lang


def merge(titles: list[Title], registi: list[str], attori: list[str] = (),
          prioritari: list[str] = ()) -> list[Title]:
    # TMDB per primo: i suoi metadati vincono.
    ordered = sorted(titles, key=lambda t: not t.id.startswith("tmdb:"))
    out: list[Title] = []
    by_id: dict[str, Title] = {}
    by_key: dict[str, list[Title]] = {}  # titolo normalizzato -> schede già tenute
    for t in ordered:
        keys = _keys(t)
        target = by_id.get(t.id) or next(
            (o for k in keys for o in by_key.get(k, []) if _same(o, t)), None)
        if target:
            _absorb(target, t)
            for k in keys:
                if target not in by_key.setdefault(k, []):
                    by_key[k].append(target)
        else:
            out.append(t)
            by_id[t.id] = t
            for k in keys:
                by_key.setdefault(k, []).append(t)
    top = {normalize(p) for p in prioritari}
    fav = {normalize(p) for p in [*registi, *attori]}
    for t in out:
        people = {normalize(p) for p in [*t.directors, *t.cast]}
        t.priority = 2 if people & top else 1 if people & fav else 0
        t.favorite = t.priority > 0
        t.sources.sort(key=lambda s: s.start_s)
    out.sort(key=lambda t: (-t.priority, min(s.start_s for s in t.sources) if t.sources else 999,
                            -(t.year or 0)))
    return out
