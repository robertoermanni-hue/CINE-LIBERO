"""Richieste HTTP con tentativi ripetuti su errori temporanei."""
import time

import requests

RETRY_STATUS = {429, 500, 502, 503, 504}
ATTEMPTS = 3
BACKOFF = 1.0  # secondi, raddoppia a ogni tentativo
TIMEOUT = 20
USER_AGENT = "CineLibero-redazione/1.0 (uso personale)"


def make_session() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    return s


def get_json(session: requests.Session, url: str, params: dict | None = None,
             headers: dict | None = None) -> dict:
    return _json(session, "GET", url, params=params, headers=headers)


def post_json(session: requests.Session, url: str, body: dict, headers: dict | None = None) -> dict:
    return _json(session, "POST", url, json=body, headers=headers)


def _json(session: requests.Session, method: str, url: str, **kwargs) -> dict:
    last: Exception | None = None
    for attempt in range(ATTEMPTS):
        try:
            r = session.request(method, url, timeout=TIMEOUT, **kwargs)
            if r.status_code not in RETRY_STATUS:
                r.raise_for_status()
                return r.json()
            last = requests.HTTPError(f"{r.status_code} su {url}", response=r)
        except (requests.ConnectionError, requests.Timeout) as e:
            last = e
        if attempt < ATTEMPTS - 1:
            time.sleep(BACKOFF * (2 ** attempt))
    raise last
