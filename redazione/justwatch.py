"""Collegamenti diretti alla pagina del film su ogni piattaforma, presi da JustWatch.

TMDB dice solo SU QUALE piattaforma c'è un film. JustWatch (da cui TMDB prende questi dati)
dà anche l'indirizzo della pagina del film e, per Android TV e telefono, il collegamento
che apre l'app ufficiale direttamente sulla scheda del film.

Per non farsi bloccare (429) non si cerca film per film: si scarica a pagine l'elenco dei
titoli gratuiti delle sole piattaforme del catalogo, con una pausa tra le pagine, e si
incrocia in locale per codice TMDB. Se JustWatch non risponde, il catalogo resta com'era.
"""
from __future__ import annotations

import logging
import time

import requests

from .http import TIMEOUT

GQL = "https://apis.justwatch.com/graphql"
FREE = {"FREE", "ADS"}
PAGE = 100
MAX_PAGES = 150
PAUSE = 1.0  # secondi tra una pagina e l'altra
WAIT_429 = 30.0  # attesa dopo un "troppe richieste"
ATTEMPTS = 5
HEADERS = {"Content-Type": "application/json", "User-Agent": "CineLibero-redazione/1.0 (uso personale)"}

PACKAGES_Q = """query P($country: Country!) {
  packages(country: $country, platform: WEB, includeAddons: false) { clearName shortName }
}"""
LIST_Q = """query L($country: Country!, $language: Language!, $first: Int!, $after: String, $filter: TitleFilter) {
  popularTitles(country: $country, first: $first, after: $after, filter: $filter) {
    pageInfo { hasNextPage endCursor }
    edges { node {
      objectType
      content(country: $country, language: $language) { externalIds { tmdbId } }
      web: offers(country: $country, platform: WEB) { monetizationType standardWebURL audioLanguages subtitleLanguages package { clearName } }
      tv: offers(country: $country, platform: ANDROID_TV) { monetizationType deeplinkURL(platform: ANDROID_TV) package { clearName } }
      phone: offers(country: $country, platform: ANDROID) { monetizationType deeplinkURL(platform: ANDROID) package { clearName } }
    } }
  }
}"""

log = logging.getLogger(__name__)


def _key(name: str) -> str:
    return "".join(ch for ch in (name or "").lower() if ch.isalnum())


def _post(session, query: str, variables: dict) -> dict:
    last: Exception | None = None
    for attempt in range(ATTEMPTS):
        try:
            r = session.post(GQL, json={"query": query, "variables": variables}, headers=HEADERS, timeout=TIMEOUT)
            if r.status_code == 429:
                wait = float(r.headers.get("Retry-After") or WAIT_429 * (attempt + 1))
                last = requests.HTTPError("429 troppe richieste")
                time.sleep(wait)
                continue
            r.raise_for_status()
            data = r.json()
            if data.get("errors"):
                raise RuntimeError(str(data["errors"])[:300])
            return data["data"]
        except (requests.ConnectionError, requests.Timeout, requests.HTTPError) as e:
            last = e
            time.sleep(PAUSE * (attempt + 1))
    raise last


def _listing(session, shorts: list[str]) -> dict[tuple[str, str], dict]:
    """Un elenco per piattaforma: JustWatch taglia ogni elenco a circa 2.000 titoli."""
    nodes: dict[tuple[str, str], dict] = {}
    for short in shorts:
        try:
            _listing_one(session, short, nodes)
        except Exception as e:
            log.warning("JustWatch elenco %s interrotto: %s", short, e)
    return nodes


def _listing_one(session, short: str, nodes: dict) -> None:
    after = None
    for _ in range(MAX_PAGES):
        data = _post(session, LIST_Q, {"country": "IT", "language": "it", "first": PAGE, "after": after,
                                       "filter": {"monetizationTypes": ["FREE", "ADS"], "packages": [short]}})
        pt = data["popularTitles"]
        for e in pt["edges"]:
            n = e["node"]
            tmdb = (n.get("content") or {}).get("externalIds", {}).get("tmdbId")
            if not tmdb:
                continue
            key = (n.get("objectType"), str(tmdb))
            if key in nodes:  # stesso titolo da un'altra piattaforma: unisce le offerte
                for f in ("web", "tv", "phone"):
                    nodes[key][f] = (nodes[key].get(f) or []) + (n.get(f) or [])
            else:
                nodes[key] = n
        if not pt["pageInfo"]["hasNextPage"]:
            break
        after = pt["pageInfo"]["endCursor"]
        time.sleep(PAUSE)


def _first(offers: list[dict], platform_key: str, field: str) -> str | None:
    for o in offers or []:
        if o.get("monetizationType") in FREE and _key(o.get("package", {}).get("clearName")) == platform_key \
                and o.get(field):
            return o[field]
    return None


def enrich_links(titles: list, session, names: dict[str, str]) -> list:
    """names: chiave piattaforma -> nome visibile (es. "raiplay" -> "RaiPlay")."""
    todo = [t for t in titles if t.id.startswith("tmdb:") and any(s.family == "platform" for s in t.sources)]
    if not todo:
        return titles
    try:
        wanted = {_key(n) for n in names.values()}
        packages = _post(session, PACKAGES_Q, {"country": "IT"})["packages"]
        shorts = sorted({p["shortName"] for p in packages if _key(p["clearName"]) in wanted})
        nodes = _listing(session, shorts)
    except Exception as e:
        log.warning("JustWatch non disponibile, collegamenti diretti saltati: %s", e)
        return titles
    found = 0
    for t in todo:
        kind, tmdb_id = t.id.split(":")[1:3]
        n = nodes.get(("SHOW" if kind == "tv" else "MOVIE", tmdb_id))
        if not n:
            continue
        hit = False
        for s in t.sources:
            if s.family != "platform":
                continue
            k = _key(names.get(s.platform, s.platform))
            web = _first(n.get("web"), k, "standardWebURL")
            tv = _first(n.get("tv"), k, "deeplinkURL")
            phone = _first(n.get("phone"), k, "deeplinkURL")
            s.url, s.deeplink_tv, s.deeplink_phone = web or s.url, tv or s.deeplink_tv, phone or s.deeplink_phone
            # lingue dell'offerta gratuita (JustWatch le dà per alcune piattaforme, es. Rakuten)
            s.audio = _first(n.get("web"), k, "audioLanguages") or s.audio
            s.subs = _first(n.get("web"), k, "subtitleLanguages") or s.subs
            hit = hit or bool(web or tv or phone)
        found += hit
    log.info("JustWatch: %d titoli nell'elenco, collegamenti diretti per %d film su %d", len(nodes), found, len(todo))
    return titles
