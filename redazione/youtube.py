"""Playlist di canali YouTube UFFICIALI elencati a mano in config/collezioni.yaml.

Una playlist diventa una scheda "serie" solo se gli episodi visibili dall'Italia
partono dal primo e sono consecutivi (regola dell'utente: serie complete o primi N).
"""
from __future__ import annotations

import logging
import re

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

log = logging.getLogger(__name__)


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


def collection_youtube_titles(session, key: str | None, cfg: Config) -> list[Title]:
    if not key:
        log.warning("YOUTUBE_API_KEY assente: canali YouTube saltati")
        return []
    out: list[Title] = []
    for c in cfg.collezioni.values():
        for handle in c.youtube_canali:
            try:
                out += youtube_titles(session, key, handle, c.name, c.youtube_escludi)
            except Exception as e:
                log.warning("YouTube %s non disponibile: %s", handle, e)
    return out
