"""Playlist di canali YouTube UFFICIALI elencati a mano in config/collezioni.yaml.

Una playlist diventa una scheda "serie" solo se gli episodi visibili dall'Italia
partono dal primo e sono consecutivi (regola dell'utente: serie complete o primi N).
"""
from __future__ import annotations

import gzip
import json
import logging
import re
from dataclasses import fields
from pathlib import Path

from .config import Config
from .http import get_json
from .models import Source, Title
from .subject import shorten

API = "https://www.googleapis.com/youtube/v3"
REGION = "IT"
MIN_EPISODES = 3
MAX_PLAYLISTS = 300
EPISODE_RE = re.compile(r"第\s*(\d+)\s*話|\b(?:episode|episodio|ep\.?)\s*(\d+)|#\s*(\d+)", re.I)
ITALIAN_RE = re.compile(r"\bita\b|italian|sub ita|sottotitol", re.I)
MULTI_SUB_RE = re.compile(r"w/\s*subti", re.I)  # "(w/subtitles)": più lingue, italiano compreso
# Versioni coreane/cinesi/giapponesi dello stesso canale: titolo in caratteri non latini.
NON_LATIN_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")

# captions.list costa 50 unità della quota giornaliera (10.000): poche chiamate per notte,
# e quello che si è già saputo si riprende dal catalogo di ieri.
MAX_CAPTION_CALLS = 25

log = logging.getLogger(__name__)


def _previous_titles(previous: Path | None) -> list[dict]:
    if not previous or not Path(previous).exists():
        return []
    try:
        with gzip.open(previous, "rt", encoding="utf-8") as f:
            return json.load(f).get("titles", [])
    except Exception as e:
        log.warning("Catalogo di ieri illeggibile per YouTube: %s", e)
        return []


def known_captions(previous: Path | None, titles: list[dict] | None = None) -> dict[str, list[str]]:
    """Dal catalogo di ieri: id del video YouTube -> lingue dei sottotitoli già scoperte."""
    out: dict[str, list[str]] = {}
    for t in titles if titles is not None else _previous_titles(previous):
        for s in t.get("sources", []):
            url = s.get("url", "")
            if s.get("yt_caps") is not None and "youtube.com/watch?v=" in url:
                out[url.split("watch?v=", 1)[1]] = s["yt_caps"]
    return out


_TITLE_FIELDS = {f.name for f in fields(Title)}
_SOURCE_FIELDS = {f.name for f in fields(Source)}


def yesterday_for(titles: list[dict], collection: str) -> list[Title]:
    """Le schede YouTube di ieri di una sezione: si usano se oggi il canale non risponde (es. quota finita)."""
    out: list[Title] = []
    for d in titles:
        if collection not in d.get("collections", []):
            continue
        yt = [Source(**{k: v for k, v in s.items() if k in _SOURCE_FIELDS})
              for s in d.get("sources", []) if s.get("platform") == "youtube"]
        if yt:
            out.append(Title(**{**{k: v for k, v in d.items() if k in _TITLE_FIELDS}, "sources": yt}))
    return out


class Captions:
    """Lingue delle tracce di sottotitoli caricate dal canale (non quelle automatiche)."""

    def __init__(self, session, key: str, known: dict[str, list[str]] | None = None,
                 budget: int = MAX_CAPTION_CALLS):
        self.session, self.key, self.known, self.budget = session, key, dict(known or {}), budget

    def langs(self, video_id: str, has_caption: bool) -> list[str] | None:
        """None = non lo sappiamo ancora (quota della notte finita)."""
        if not has_caption:
            return []
        if video_id in self.known:
            return self.known[video_id]
        if self.budget <= 0:
            return None
        self.budget -= 1
        try:
            data = get_json(self.session, f"{API}/captions",
                            params={"part": "snippet", "videoId": video_id, "key": self.key})
        except Exception as e:
            log.warning("Sottotitoli di %s non letti: %s", video_id, e)
            self.budget = 0  # di solito è la quota finita: inutile insistere e consumare il resto
            return None
        langs = sorted({(it.get("snippet", {}).get("language") or "")[:2].lower()
                        for it in data.get("items", [])
                        if it.get("snippet", {}).get("trackKind", "").lower() != "asr"} - {""})
        self.known[video_id] = langs
        return langs


def episode_number(title: str) -> int | None:
    m = EPISODE_RE.search(title or "")
    if not m:
        return None
    return int(next(g for g in m.groups() if g))


def _pages(session, path: str, key: str, **params):
    token = None
    while True:
        data = get_json(session, f"{API}/{path}", params={**params, "key": key, "maxResults": 50,
                                                          **({"pageToken": token} if token else {})})
        yield from data.get("items", [])
        token = data.get("nextPageToken")
        if not token:
            return


def _watchable(session, key: str, video_ids: list[str]) -> set[str]:
    ok: set[str] = set()
    for i in range(0, len(video_ids), 50):
        data = get_json(session, f"{API}/videos", params={
            "part": "status,contentDetails", "id": ",".join(video_ids[i:i + 50]), "key": key})
        for v in data.get("items", []):
            st, rr = v.get("status", {}), v.get("contentDetails", {}).get("regionRestriction", {})
            blocked = REGION in rr.get("blocked", []) or ("allowed" in rr and REGION not in rr["allowed"])
            if st.get("privacyStatus") == "public" and st.get("embeddable", True) and not blocked:
                ok.add(v["id"])
    return ok


def _first_run(numbers: set[int]) -> int:
    n = 0
    while n + 1 in numbers:
        n += 1
    return n


def youtube_titles(session, key: str, handle: str, collection: str, exclude: list[str] = ()) -> list[Title]:
    channels = get_json(session, f"{API}/channels", params={"part": "id", "forHandle": handle, "key": key})
    if not channels.get("items"):
        log.warning("Canale YouTube non trovato: %s", handle)
        return []
    channel_id = channels["items"][0]["id"]
    titles: list[Title] = []
    for n, pl in enumerate(_pages(session, "playlists", key, part="snippet,contentDetails", channelId=channel_id)):
        if n >= MAX_PLAYLISTS:
            break
        if pl.get("contentDetails", {}).get("itemCount", 0) < MIN_EPISODES:
            continue
        pl_name = pl.get("snippet", {}).get("title", "")
        if NON_LATIN_RE.search(pl_name) or any(w.lower() in pl_name.lower() for w in exclude):
            continue
        try:
            t = _playlist_title(session, key, pl, collection)
        except Exception as e:
            log.warning("Playlist %s saltata: %s", pl.get("id"), e)
            continue
        if t:
            titles.append(t)
    return titles


def _playlist_title(session, key: str, pl: dict, collection: str) -> Title | None:
    by_number: dict[int, str] = {}
    for item in _pages(session, "playlistItems", key, part="snippet,contentDetails", playlistId=pl["id"]):
        num = episode_number(item.get("snippet", {}).get("title", ""))
        if num is not None and num not in by_number:
            by_number[num] = item["contentDetails"]["videoId"]
    if 1 not in by_number:
        return None
    candidates = [by_number[i] for i in range(1, _first_run(set(by_number)) + 1)]
    ok = _watchable(session, key, candidates)
    last = _first_run({i for i, v in by_number.items() if v in ok})
    if last < MIN_EPISODES:
        return None
    sn = pl.get("snippet", {})
    name = sn.get("title", pl["id"])
    return Title(
        id=f"yt:{pl['id']}", kind="tv", title=name, year=None, directors=[], countries=[], runtime_min=None,
        genres=[], subject=shorten(sn.get("description", "")), subject_source="youtube",
        collections=[collection], episodes={"from": 1, "to": last, "total": None},
        sources=[Source(platform="youtube", family="platform", url=f"https://www.youtube.com/playlist?list={pl['id']}",
                        start_s=5, ads="short", login=False, lang="", downloadable=False,
                        subs=["it"] if ITALIAN_RE.search(name) else ["multi"] if MULTI_SUB_RE.search(name) else [])],
    )


def collection_youtube_titles(session, key: str | None, cfg: Config,
                              previous: Path | None = None) -> list[Title]:
    if not key:
        log.warning("YOUTUBE_API_KEY assente: canali YouTube saltati")
        return []
    yesterday = _previous_titles(previous)
    caps = Captions(session, key, known_captions(previous, yesterday))
    out: list[Title] = []
    for c in cfg.collezioni.values():
        failed = False
        for handle in c.youtube_canali:
            try:
                out += youtube_titles(session, key, handle, c.name, c.youtube_escludi)
            except Exception as e:
                failed = True
                log.warning("YouTube %s non disponibile: %s", handle, e)
        canali = c.youtube_film if isinstance(c.youtube_film, list) else [c.youtube_film] if c.youtube_film else []
        for film_cfg in canali:  # una sezione può raccogliere più canali
            try:
                out += youtube_films(session, key, film_cfg, c.name, caps)
            except Exception as e:
                failed = True
                log.warning("YouTube %s non disponibile: %s", film_cfg.get("canale"), e)
        if failed:
            have = {t.id for t in out}
            old_titles = [t for t in yesterday_for(yesterday, c.name) if t.id not in have]
            out += old_titles
            log.warning("YouTube, sezione %s: riprese %d schede dal catalogo di ieri", c.name, len(old_titles))
    return out


# --- Film interi da canali ufficiali (AAMOD, Mosfilm, Film&Clips, Archivio Luce...) ---

DURATION_RE = re.compile(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?")
FULL_MOVIE_RE = re.compile(r"\s*[-–|]?\s*(film (completo|intero)|full movie)(\s*/\s*(film (completo|intero)|full movie))*\s*$", re.I)
YEAR_RE = re.compile(r"\((1[89]\d\d|20\d\d)\)")  # solo l'anno tra parentesi: "2001: Odissea…" non è un anno


def _minutes(iso: str) -> int:
    m = DURATION_RE.fullmatch(iso or "")
    if not m:
        return 0
    d, h, mi, _ = (int(x or 0) for x in m.groups())
    return d * 1440 + h * 60 + mi


def _clean_title(raw: str) -> tuple[str, int | None]:
    """'The Red Tent (1969) - Kalatozov | Drama | Mosfilm 4K' -> ('The Red Tent', 1969)."""
    y = YEAR_RE.search(raw)
    year = int(y.group(1)) if y else None
    # Con l'anno tra parentesi il titolo è ciò che lo precede ("Titolo (1969) - Regista | Canale");
    # senza, si taglia solo su " | " e " — " (il " - " fa parte di molti titoli).
    name = raw[:y.start()] if y else raw
    name = FULL_MOVIE_RE.sub("", name)
    name = re.split(r"\s+[|–—]\s+", name)[0]
    name = name.strip(" .-|")
    return name or raw, year


def youtube_films(session, key: str, cfg: dict, collection: str, caps: Captions | None = None) -> list[Title]:
    """cfg: {"canale": "@handle", "min_minuti": 45, "lingua": "it" (facoltativa), "max_video": 1500}"""
    ch = get_json(session, f"{API}/channels", params={"part": "contentDetails", "forHandle": cfg["canale"], "key": key})
    if not ch.get("items"):
        log.warning("Canale YouTube non trovato: %s", cfg["canale"])
        return []
    uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids: list[str] = []
    for item in _pages(session, "playlistItems", key, part="contentDetails", playlistId=uploads):
        ids.append(item["contentDetails"]["videoId"])
        if len(ids) >= cfg.get("max_video", 1500):
            break
    min_min, max_min, lang = cfg.get("min_minuti", 45), cfg.get("max_minuti", 240), cfg.get("lingua")
    escludi = [w.lower() for w in cfg.get("escludi", [])]
    out: list[Title] = []
    for i in range(0, len(ids), 50):
        data = get_json(session, f"{API}/videos", params={
            "part": "snippet,status,contentDetails", "id": ",".join(ids[i:i + 50]), "key": key})
        for v in data.get("items", []):
            st, cd, sn = v.get("status", {}), v.get("contentDetails", {}), v.get("snippet", {})
            rr = cd.get("regionRestriction", {})
            blocked = REGION in rr.get("blocked", []) or ("allowed" in rr and REGION not in rr["allowed"])
            audio = (sn.get("defaultAudioLanguage") or sn.get("defaultLanguage") or "")[:2]
            minutes = _minutes(cd.get("duration"))
            # lingua: si scarta solo chi ne dichiara un'altra; chi non la dichiara resta (molti canali non la compilano)
            if blocked or st.get("privacyStatus") != "public" or not (min_min <= minutes <= max_min) \
                    or (lang and audio and audio != lang) or any(w in sn.get("title", "").lower() for w in escludi):
                continue
            name, year = _clean_title(sn.get("title", ""))
            audio = audio or cfg.get("audio", "")  # lingua del canale per chi non la dichiara
            tracks = caps.langs(v["id"], cd.get("caption") == "true") if caps else None
            subs = ["it"] if ITALIAN_RE.search(sn.get("title", "")) else []
            subs = sorted(set(subs) | set(tracks or []))
            out.append(Title(
                id=f"yt:v:{v['id']}", kind="movie", title=name, year=year, directors=[], countries=[],
                runtime_min=minutes, genres=[], subject=shorten(sn.get("description", "")), subject_source="youtube",
                collections=[collection],
                sources=[Source(platform="youtube", family="platform", url=f"https://www.youtube.com/watch?v={v['id']}",
                                start_s=5, ads="short", login=False, lang=audio, downloadable=False, subs=subs,
                                yt_caps=tracks)]))
    log.info("YouTube %s: %d film interi su %d video, %d con sottotitoli del canale", cfg["canale"], len(out),
             len(ids), sum(bool(t.sources[0].yt_caps) for t in out))
    return out
