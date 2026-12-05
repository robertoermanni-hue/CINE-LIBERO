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
    data = get_json(session, SEARCH, headers=HEADERS, params={
        "query": text, "limit": 15, "searchTypes": "tv" if kind == "tv" else "movies",
        "includeMetadata": 1, "searchProviders": "discover,plexAVOD"})
    out = []
    for block in data.get("MediaContainer", {}).get("SearchResults", []) or []:
        for item in block.get("SearchResult", []) or []:
            md = item.get("Metadata") or {}
            if md.get("slug"):
                out.append(md)
    return out


def _match(t: Title, candidates: list[dict]) -> dict | None:
    names = {normalize(x) for x in (t.title, t.original_title) if x}
    for md in candidates:
        same_name = normalize(md.get("title")) in names
        year = md.get("year")
        same_year = t.year is None or (year is not None and abs(int(year) - t.year) <= 1)
        if same_name and same_year:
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
            for text in dict.fromkeys(x for x in (t.title, t.original_title) if x):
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
