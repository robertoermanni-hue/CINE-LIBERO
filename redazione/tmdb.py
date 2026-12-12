"""Client TMDB: trova titoli gratuiti (free/ads) in Italia e li trasforma in Title."""
from __future__ import annotations

import logging

from .collections import matches
from .config import Collection, Config, GenreRule
from .http import get_json
from .models import Source, Title
from .subject import shorten

API = "https://api.themoviedb.org/3"
REGION = "IT"
FREE_TYPES = ("free", "ads")
MAX_PAGES = 10
CAST_SIZE = 6
UNKNOWN_PLATFORM = {"start_s": 15, "ads": "breaks", "login": False}

log = logging.getLogger(__name__)


class Tmdb:
    def __init__(self, token: str, session):
        self.session = session
        self.headers = {"Authorization": f"Bearer {token}", "accept": "application/json"}
        self._keyword_ids: dict[str, int | None] = {}
        self.seen_providers: dict[str, str] = {}  # piattaforme fuori config: chiave -> nome

    def _get(self, path: str, **params) -> dict:
        return get_json(self.session, f"{API}{path}", params=params or None, headers=self.headers)

    def free_provider_ids(self) -> dict[int, str]:
        data = self._get("/watch/providers/movie", watch_region=REGION, language="it-IT")
        return {p["provider_id"]: p["provider_name"] for p in data.get("results", [])}

    def _keyword_id(self, name: str) -> int | None:
        if name not in self._keyword_ids:
            results = self._get("/search/keyword", query=name).get("results", [])
            exact = [r for r in results if r["name"].lower() == name.lower()]
            pick = (exact or results or [None])[0]
            self._keyword_ids[name] = pick["id"] if pick else None
            if pick is None:
                log.warning("Parola chiave TMDB non trovata: %s", name)
        return self._keyword_ids[name]

    def discover(self, kind: str, rule: GenreRule) -> list[int]:
        genres = rule.tmdb_movie_genres if kind == "movie" else rule.tmdb_tv_genres
        queries = []
        if genres:
            queries.append({"with_genres": "|".join(map(str, genres))})
        kw_ids = [k for k in (self._keyword_id(n) for n in rule.keywords) if k is not None]
        if kw_ids:
            queries.append({"with_keywords": "|".join(map(str, kw_ids))})
        queries += [{**q, "with_origin_country": REGION} for q in queries]  # più cinema italiano
        return self._discover_pages(kind, queries)

    def _discover_pages(self, kind: str, queries: list[dict]) -> list[int]:
        ids: list[int] = []
        for q in queries:
            page, total = 1, 1
            while page <= min(total, MAX_PAGES):
                data = self._get(f"/discover/{kind}", watch_region=REGION,
                                 with_watch_monetization_types="free|ads",
                                 sort_by="popularity.desc", page=page, **q)
                total = data.get("total_pages", 1)
                ids += [r["id"] for r in data.get("results", []) if r["id"] not in ids]
                page += 1
        return ids

    def _credits(self, name: str, department: str) -> dict | None:
        people = self._get("/search/person", query=name).get("results", [])
        match = [p for p in people if p.get("known_for_department") == department] or people
        if not match:
            log.warning("Persona non trovata su TMDB: %s", name)
            return None
        return self._get(f"/person/{match[0]['id']}/movie_credits")

    @staticmethod
    def _unique(ids) -> list[int]:
        return list(dict.fromkeys(ids))

    def discover_collection(self, kind: str, c: Collection) -> list[int]:
        if c.solo_serie and kind != "tv":
            return []
        date_field = "primary_release_date.lte" if kind == "movie" else "first_air_date.lte"
        queries = []
        if c.tmdb_companies:
            queries.append({"with_companies": "|".join(map(str, c.tmdb_companies))})
        kw_ids = [k for k in (self._keyword_id(n) for n in c.keywords) if k is not None]
        if kw_ids:
            queries.append({"with_keywords": "|".join(map(str, kw_ids))})
        if c.generi_tmdb:
            q = {"with_genres": "|".join(map(str, c.generi_tmdb))}
            if c.paese_origine:
                q["with_origin_country"] = c.paese_origine
            if c.anno_max:
                q[date_field] = f"{c.anno_max}-12-31"
            queries.append(q)
        return self._discover_pages(kind, queries)

    def search_tv(self, name: str) -> int | None:
        results = self._get("/search/tv", query=name, language="it-IT").get("results", [])
        return results[0]["id"] if results else None

    def director_titles(self, name: str) -> list[int]:
        credits = self._credits(name, "Directing") or {}
        return self._unique(c["id"] for c in credits.get("crew", []) if c.get("job") == "Director")

    def actor_titles(self, name: str) -> list[int]:
        credits = self._credits(name, "Acting") or {}
        return self._unique(c["id"] for c in credits.get("cast", []))

    def title(self, kind: str, tmdb_id: int, cfg: Config) -> Title | None:
        d = self._get(f"/{kind}/{tmdb_id}", language="it-IT",
                      append_to_response="credits,keywords,watch/providers")
        name = d.get("title") or d.get("name") or ""
        sources = self._sources(d, name, cfg)
        if not sources:
            return None
        overview, subject_source = d.get("overview") or "", "tmdb-it"
        if not overview.strip():
            overview = self._get(f"/{kind}/{tmdb_id}", language="en-US").get("overview") or ""
            subject_source = "tmdb-en"
        date = d.get("release_date") or d.get("first_air_date") or ""
        runtime = d.get("runtime") or (d.get("episode_run_time") or [None])[0]
        if kind == "movie":
            directors = [c["name"] for c in d.get("credits", {}).get("crew", []) if c.get("job") == "Director"]
        else:
            directors = [c["name"] for c in d.get("created_by", [])]
        cast = [c["name"] for c in sorted(d.get("credits", {}).get("cast", []),
                                         key=lambda c: c.get("order", 999))][:CAST_SIZE]
        countries = [c["iso_3166_1"] for c in d.get("production_countries", [])] or d.get("origin_country", [])
        year = int(date[:4]) if date[:4].isdigit() else None
        collections = [c.name for c in cfg.collezioni.values() if matches(
            c, title=f"{name} {d.get('original_title') or d.get('original_name') or ''}", year=year,
            companies=[x["id"] for x in d.get("production_companies", [])],
            genre_ids=[g["id"] for g in d.get("genres", [])],
            countries=list({*countries, *d.get("origin_country", [])}), people=[*directors, *cast],
            kind=kind, keywords=[k["name"] for k in d.get("keywords", {}).get("keywords", d.get("keywords", {}).get("results", []))])]
        episodes = None
        if kind == "tv" and d.get("number_of_episodes"):
            n = d["number_of_episodes"]
            episodes = {"from": 1, "to": n, "total": n}
        return Title(
            id=f"tmdb:{kind}:{tmdb_id}", kind=kind, title=name,
            original_title=d.get("original_title") or d.get("original_name"),
            orig_lang=d.get("original_language") or None,
            year=year, collections=collections, episodes=episodes,
            directors=directors, cast=cast, countries=countries, runtime_min=runtime,
            genres=self._genres(d, kind, cfg), subject=shorten(overview),
            subject_source=subject_source, sources=sources,
        )

    @staticmethod
    def _genres(d: dict, kind: str, cfg: Config) -> list[str]:
        gids = {g["id"] for g in d.get("genres", [])}
        kw = d.get("keywords", {})
        kwnames = {k["name"].lower() for k in kw.get("keywords", kw.get("results", []))}
        out = []
        for label, rule in cfg.generi.items():
            rule_g = rule.tmdb_movie_genres if kind == "movie" else rule.tmdb_tv_genres
            if gids & set(rule_g) or kwnames & {k.lower() for k in rule.keywords}:
                out.append(label)
        return out

    def _sources(self, d: dict, name: str, cfg: Config) -> list[Source]:
        it = d.get("watch/providers", {}).get("results", {}).get(REGION, {})
        by_id = {pid: (key, p) for key, p in cfg.piattaforme.items() for pid in p.tmdb_provider_ids}
        out: list[Source] = []
        seen: set[str] = set()
        for mtype in FREE_TYPES:
            for prov in it.get(mtype, []):
                if prov["provider_id"] in cfg.escluse_tmdb:
                    continue
                if prov["provider_id"] in by_id:
                    key, p = by_id[prov["provider_id"]]
                    info = {"start_s": p.start_s, "ads": p.ads, "login": p.login}
                elif cfg.solo_piattaforme_note:
                    continue  # piattaforma sconosciuta (spesso solo web, senza app per TV): scartata
                else:
                    key, info = f"tmdb-{prov['provider_id']}", UNKNOWN_PLATFORM
                    self.seen_providers[key] = prov.get("provider_name", key)
                if key in seen:
                    continue
                seen.add(key)
                out.append(Source(platform=key, family="platform", url=it.get("link", ""),
                                  lang="", subs=[], downloadable=False, query=name, **info))
        return out
