"""Collegamenti diretti alla pagina del film su ogni piattaforma, presi da JustWatch.

TMDB dice solo SU QUALE piattaforma c'è un film. JustWatch (da cui TMDB prende questi dati)
dà anche l'indirizzo della pagina del film e, per Android TV e telefono, il collegamento
che apre l'app ufficiale direttamente sulla scheda del film.
Se JustWatch non risponde, il catalogo resta com'era: l'app aprirà la piattaforma come prima.
"""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

from .http import post_json
from .models import Title

GQL = "https://apis.justwatch.com/graphql"
FREE = {"FREE", "ADS"}
WORKERS = 4
QUERY = """
query Cerca($country: Country!, $language: Language!, $first: Int!, $filter: TitleFilter) {
  popularTitles(country: $country, first: $first, filter: $filter) {
    edges { node {
      objectType
      content(country: $country, language: $language) { externalIds { tmdbId } }
      web: offers(country: $country, platform: WEB) { monetizationType standardWebURL package { clearName } }
      tv: offers(country: $country, platform: ANDROID_TV) { monetizationType deeplinkURL(platform: ANDROID_TV) package { clearName } }
      phone: offers(country: $country, platform: ANDROID) { monetizationType deeplinkURL(platform: ANDROID) package { clearName } }
    } }
  }
}"""

log = logging.getLogger(__name__)


def _key(name: str) -> str:
    return "".join(ch for ch in (name or "").lower() if ch.isalnum())


def _search(session, text: str) -> list[dict]:
    body = {"query": QUERY, "variables": {"country": "IT", "language": "it", "first": 5,
                                          "filter": {"searchQuery": text}}}
    data = post_json(session, GQL, body, headers={"Content-Type": "application/json"})
    return [e["node"] for e in (data.get("data") or {}).get("popularTitles", {}).get("edges", [])]


def _find(session, t: Title) -> dict | None:
    kind, tmdb_id = t.id.split(":")[1:3]
    wanted_type = "SHOW" if kind == "tv" else "MOVIE"
    for text in dict.fromkeys(x for x in (t.title, t.original_title) if x):
        for n in _search(session, text):
            if n.get("objectType") == wanted_type and \
                    str((n.get("content") or {}).get("externalIds", {}).get("tmdbId")) == tmdb_id:
                return n
    return None


def _first(offers: list[dict], platform_name: str, field: str) -> str | None:
    for o in offers or []:
        if o.get("monetizationType") in FREE and _key(o.get("package", {}).get("clearName")) == platform_name \
                and o.get(field):
            return o[field]
    return None


def _enrich(session, t: Title, names: dict[str, str]) -> None:
    try:
        n = _find(session, t)
    except Exception as e:
        log.warning("JustWatch %s: %s", t.id, e)
        return
    if not n:
        return
    for s in t.sources:
        if s.family != "platform":
            continue
        name = _key(names.get(s.platform, s.platform))
        s.url = _first(n.get("web"), name, "standardWebURL") or s.url
        s.deeplink_tv = _first(n.get("tv"), name, "deeplinkURL") or s.deeplink_tv
        s.deeplink_phone = _first(n.get("phone"), name, "deeplinkURL") or s.deeplink_phone


def enrich_links(titles: list[Title], session, names: dict[str, str]) -> list[Title]:
    """names: chiave piattaforma -> nome visibile (es. "raiplay" -> "RaiPlay")."""
    todo = [t for t in titles if t.id.startswith("tmdb:") and any(s.family == "platform" for s in t.sources)]
    if todo:
        with ThreadPoolExecutor(max_workers=WORKERS) as pool:
            list(pool.map(lambda t: _enrich(session, t, names), todo))
        found = sum(1 for t in todo if any(s.deeplink_tv or "themoviedb" not in s.url for s in t.sources))
        log.info("JustWatch: collegamenti diretti per %d titoli su %d", found, len(todo))
    return titles
