"""Toglie i file "Guarda subito" che non rispondono più."""
from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

import requests

from .models import Title

TIMEOUT = 20
log = logging.getLogger(__name__)


def _alive(session: requests.Session, url: str) -> bool:
    try:
        return session.head(url, allow_redirects=True, timeout=TIMEOUT).status_code < 400
    except requests.RequestException:
        return False


def drop_dead_direct_links(titles: list[Title], session: requests.Session, workers: int = 8) -> list[Title]:
    urls = {s.url for t in titles for s in t.sources if s.family == "direct"}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        alive = dict(zip(urls, pool.map(lambda u: _alive(session, u), urls)))
    dead = [u for u, ok in alive.items() if not ok]
    if dead:
        log.warning("%d link diretti non raggiungibili, tolti", len(dead))
    out = []
    for t in titles:
        t.sources = [s for s in t.sources if s.family != "direct" or alive[s.url]]
        if t.sources:
            out.append(t)
    return out
