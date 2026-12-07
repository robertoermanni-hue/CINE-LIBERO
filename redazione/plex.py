"""Collegamenti diretti ai film su Plex, cercati sul servizio pubblico di Plex (senza account).

JustWatch copre solo una parte del catalogo gratuito di Plex: per gli altri film l'app
apriva Plex sulla home. Qui si cerca il film su Plex per titolo (italiano, poi originale)
e si abbina per titolo e anno; il link apre l'app Plex direttamente sulla scheda del film.
"""
from __future__ import annotations

import logging
import time
import uuid

from .http import get_json
from .merge import normalize
from .models import Title

SEARCH = "https://discover.provider.plex.tv/library/search"
PLEX_PKG = "com.plexapp.android"
PAUSE = 0.3
HEADERS = {"X-Plex-Product": "CineLibero", "X-Plex-Client-Identifier": str(uuid.uuid4()), "Accept": "application/json"}

log = logging.getLogger(__name__)


def _search(session, text: str, kind: str) -> list[dict]:
    """Risultati del catalogo Plex vero e proprio (blocco "plex"); quelli "external" non si guardano su Plex."""
    data = get_json(session, SEARCH, headers=HEADERS, params={
        "query": text, "limit": 15, "searchTypes": "tv" if kind == "tv" else "movies",
        "includeMetadata": 1, "searchProviders": "discover,plexAVOD"})
    out = []
    for block in data.get("MediaContainer", {}).get("SearchResults", []) or []:
        if block.get("id") not in (None, "plex"):
            continue
        for item in block.get("SearchResult", []) or []:
            md = item.get("Metadata") or {}
            if md.get("slug"):
                out.append(md)
    return out


def _names(t: Title) -> set[str]:
    """Titolo italiano, originale e le sue parti ("Why We Fight: The Nazis Strike" -> anche "The Nazis Strike")."""
    out = set()
    for x in (t.title, t.original_title):
        if not x:
            continue
        out.add(normalize(x))
        for sep in (":", " - ", " – "):
            if sep in x:
                out.update(normalize(part) for part in x.split(sep))
    return {n for n in out if len(n) >= 3}


def _slug_name(md: dict) -> str:
    """Lo slug senza l'anno finale: "padre-2016" -> "padre"."""
    words = (md.get("slug") or "").split("-")
    while words and words[-1].isdigit():
        words.pop()
    return normalize(" ".join(words))


def _minutes_ok(t: Title, md: dict, tol: int) -> bool:
    """Durata compatibile (entro tol minuti). Falso se una delle due non è nota."""
    ms = md.get("duration")
    if not ms or not t.runtime_min:
        return False
    return abs(int(ms) / 60000 - t.runtime_min) <= tol


def _match(t: Title, candidates: list[dict]) -> dict | None:
    names = _names(t)
    for md in candidates:
        year = md.get("year")
        gap = None if (t.year is None or year is None) else abs(int(year) - t.year)
        if normalize(md.get("title")) not in names and _slug_name(md) not in names:
            continue
        if t.year is None or (gap is not None and gap <= 1):
            return md
        # stesso titolo ma anno diverso di qualche anno (festival / uscita tardiva): serve anche la durata
        if gap is not None and gap <= 5 and _minutes_ok(t, md, 5):
            return md
    # Titolo tradotto ("La storia di Qiu Ju" -> "The Story of Qiu Ju"): Plex trova il film col titolo
    # italiano ma lo chiama in inglese. Vale solo il primo risultato, con anno identico e durata uguale.
    translated = bool(t.original_title) and normalize(t.original_title) != normalize(t.title)
    if translated and candidates:
        md = candidates[0]
        if t.year is not None and md.get("year") is not None and int(md["year"]) == t.year and _minutes_ok(t, md, 3):
            return md
    return None


def links_for(slug: str, kind: str) -> tuple[str, str]:
    path = f"{'show' if kind == 'tv' else 'movie'}/{slug}"
    return (f"https://watch.plex.tv/{path}",
            f"intent://watch.plex.tv/{path}#Intent;scheme=https;package={PLEX_PKG};end")


def _normalize_existing(titles: list[Title]) -> None:
    """Link Plex già noti (da JustWatch): indirizzo pulito e app Plex indicata esplicitamente."""
    for t in titles:
        for s in t.sources:
            if s.platform == "plex" and "watch.plex.tv/" in s.url:
                path = s.url.split("watch.plex.tv/", 1)[1].split("?", 1)[0]
                kind, _, slug = path.partition("/")
                if slug:
                    s.url, d = links_for(slug, "tv" if kind == "show" else "movie")
                    s.deeplink_tv = s.deeplink_phone = d


def enrich_plex(titles: list[Title], session) -> list[Title]:
    _normalize_existing(titles)
    todo = [t for t in titles if any(s.platform == "plex" and "watch.plex.tv" not in s.url for s in t.sources)]
    found = 0
    for t in todo:
        try:
            md = None
            parts = [p.strip() for p in (t.original_title or "").split(":")[1:]]
            for text in dict.fromkeys(x for x in (t.title, t.original_title, *parts) if x):
                md = _match(t, _search(session, text, t.kind))
                time.sleep(PAUSE)
                if md:
                    break
        except Exception as e:
            log.warning("Plex %s: %s", t.id, e)
            continue
        if not md:
            continue
        url, deeplink = links_for(md["slug"], t.kind)
        for s in t.sources:
            if s.platform == "plex":
                s.url, s.deeplink_tv, s.deeplink_phone = url, deeplink, deeplink
        found += 1
    if todo:
        log.info("Plex: collegamenti diretti trovati per %d film su %d senza link", found, len(todo))
    return titles
