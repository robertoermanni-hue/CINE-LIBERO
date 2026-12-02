import json

import pytest
import responses

from redazione import http, justwatch
from redazione.justwatch import GQL, enrich_links
from redazione.models import Source, Title


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(http, "BACKOFF", 0)
    monkeypatch.setattr(justwatch, "PAUSE", 0)
    monkeypatch.setattr(justwatch, "WAIT_429", 0)


NAMES = {"raiplay": "RaiPlay", "plex": "Plex", "sound": "Rai Play Sound"}
PACKAGES = {"data": {"packages": [
    {"clearName": "Rai Play", "shortName": "rai"}, {"clearName": "Plex", "shortName": "plx"},
    {"clearName": "Rai Play Sound", "shortName": "rps"}, {"clearName": "Now TV", "shortName": "ntv"}]}}


def title(id="tmdb:movie:829051", kind="movie", platforms=("raiplay",)):
    return Title(id=id, kind=kind, title="Papà scatenato", year=2023, directors=[], countries=[], runtime_min=None,
                 genres=[], subject="", subject_source="tmdb-it",
                 sources=[Source(p, "platform", "https://www.themoviedb.org/x", 10, "breaks", True, "it", [], False,
                                 query="Papà scatenato") for p in platforms])


def node(tmdb_id, object_type="MOVIE", web=(), tv=(), phone=()):
    return {"node": {"objectType": object_type, "content": {"externalIds": {"tmdbId": str(tmdb_id)}},
                     "web": [{"monetizationType": m, "standardWebURL": u, "package": {"clearName": n}} for m, n, u in web],
                     "tv": [{"monetizationType": m, "deeplinkURL": u, "package": {"clearName": n}} for m, n, u in tv],
                     "phone": [{"monetizationType": m, "deeplinkURL": u, "package": {"clearName": n}} for m, n, u in phone]}}


def page(*nodes, next_cursor=None):
    responses.post(GQL, json={"data": {"popularTitles": {
        "pageInfo": {"hasNextPage": next_cursor is not None, "endCursor": next_cursor}, "edges": list(nodes)}}})


@responses.activate
def test_paged_listing_filtered_by_our_platforms_sets_links():
    responses.post(GQL, json=PACKAGES)
    page(node(1578, web=[("ADS", "Rai Play", "https://www.raiplay.it/programmi/toro")]), next_cursor="c1")
    page(node(829051, web=[("FLATRATE", "Now TV", "https://nowtv"), ("ADS", "Rai Play", "https://www.raiplay.it/programmi/papa")],
              tv=[("ADS", "Rai Play", "intent://tv")], phone=[("ADS", "Rai Play", "intent://ph")]))
    [t] = enrich_links([title()], http.make_session(), NAMES)
    s = t.sources[0]
    assert (s.url, s.deeplink_tv, s.deeplink_phone) == ("https://www.raiplay.it/programmi/papa", "intent://tv", "intent://ph")
    listing = json.loads(responses.calls[1].request.body)["variables"]
    assert listing["filter"]["packages"] == ["plx"]  # un elenco per piattaforma
    assert listing["filter"]["monetizationTypes"] == ["FREE", "ADS"]
    assert json.loads(responses.calls[2].request.body)["variables"]["after"] == "c1"
    assert [json.loads(c.request.body)["variables"]["filter"]["packages"] for c in responses.calls[3:]] == [["rai"], ["rps"]]


@responses.activate
def test_tv_kind_matches_show_only():
    responses.post(GQL, json=PACKAGES)
    page(node(829051, "MOVIE", web=[("ADS", "Rai Play", "https://film")]),
         node(829051, "SHOW", web=[("ADS", "Rai Play", "https://serie")]))
    [t] = enrich_links([title(id="tmdb:tv:829051", kind="tv")], http.make_session(), NAMES)
    assert t.sources[0].url == "https://serie"


@responses.activate
def test_platform_matched_by_exact_name_not_prefix():
    responses.post(GQL, json=PACKAGES)
    page(node(829051, web=[("ADS", "Rai Play Sound", "https://sound"), ("FREE", "Plex", "https://plex/p")]))
    [t] = enrich_links([title(platforms=("raiplay", "plex"))], http.make_session(), NAMES)
    assert [s.url for s in t.sources] == ["https://www.themoviedb.org/x", "https://plex/p"]


@responses.activate
def test_429_is_retried_then_continues():
    responses.post(GQL, json=PACKAGES)
    responses.post(GQL, status=429)
    page(node(829051, web=[("ADS", "Rai Play", "https://ok")]))
    [t] = enrich_links([title()], http.make_session(), NAMES)
    assert t.sources[0].url == "https://ok"


@responses.activate
def test_justwatch_down_keeps_catalog():
    for _ in range(10):
        responses.post(GQL, status=503)
    [t] = enrich_links([title()], http.make_session(), NAMES)
    assert t.sources[0].url == "https://www.themoviedb.org/x"


def test_no_tmdb_titles_no_requests():
    t = title(id="ia:x")
    assert enrich_links([t], None, NAMES) == [t]
