import json

import pytest
import responses

from redazione import http
from redazione.justwatch import GQL, enrich_links
from redazione.models import Source, Title


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(http, "BACKOFF", 0)


NAMES = {"raiplay": "RaiPlay", "plex": "Plex", "tmdb-999": "Rai Play Sound"}


def title(id="tmdb:movie:829051", kind="movie", platforms=("raiplay",), name="Papà scatenato"):
    return Title(id=id, kind=kind, title=name, year=2023, directors=[], countries=[], runtime_min=None, genres=[],
                 subject="", subject_source="tmdb-it",
                 sources=[Source(p, "platform", "https://www.themoviedb.org/x", 10, "breaks", True, "it", [], False,
                                 query=name) for p in platforms])


def node(tmdb_id, object_type="MOVIE", web=(), tv=(), phone=()):
    return {"node": {"objectType": object_type, "content": {"externalIds": {"tmdbId": str(tmdb_id)}},
                     "web": [{"monetizationType": m, "standardWebURL": u, "package": {"clearName": n}} for m, n, u in web],
                     "tv": [{"monetizationType": m, "deeplinkURL": u, "package": {"clearName": n}} for m, n, u in tv],
                     "phone": [{"monetizationType": m, "deeplinkURL": u, "package": {"clearName": n}} for m, n, u in phone]}}


def reply(*nodes):
    responses.post(GQL, json={"data": {"popularTitles": {"edges": list(nodes)}}})


@responses.activate
def test_sets_web_url_and_deeplinks_for_matching_tmdb_id():
    reply(node(1578, web=[("ADS", "Rai Play", "https://www.raiplay.it/programmi/toro")]),
          node(829051, web=[("FLATRATE", "Now TV", "https://nowtv"), ("ADS", "Rai Play", "https://www.raiplay.it/programmi/papascatenato")],
               tv=[("ADS", "Rai Play", "intent://androidtv.rainet.it/x#Intent;scheme=raiplaytv;end")],
               phone=[("ADS", "Rai Play", "intent://raiplay/x#Intent;scheme=raiplay;end")]))
    [t] = enrich_links([title()], http.make_session(), NAMES)
    s = t.sources[0]
    assert s.url == "https://www.raiplay.it/programmi/papascatenato"
    assert s.deeplink_tv == "intent://androidtv.rainet.it/x#Intent;scheme=raiplaytv;end"
    assert s.deeplink_phone == "intent://raiplay/x#Intent;scheme=raiplay;end"
    sent = json.loads(responses.calls[0].request.body)
    assert sent["variables"]["filter"]["searchQuery"] == "Papà scatenato"
    assert sent["variables"]["country"] == "IT"


@responses.activate
def test_no_matching_tmdb_id_leaves_source_unchanged():
    reply(node(1, web=[("ADS", "Rai Play", "https://www.raiplay.it/altro")]))
    responses.post(GQL, json={"data": {"popularTitles": {"edges": []}}})
    [t] = enrich_links([title()], http.make_session(), NAMES)
    assert t.sources[0].url == "https://www.themoviedb.org/x" and t.sources[0].deeplink_tv is None


@responses.activate
def test_tv_kind_requires_show_object_type():
    reply(node(829051, object_type="MOVIE", web=[("ADS", "Rai Play", "https://www.raiplay.it/film")]),
          node(829051, object_type="SHOW", web=[("ADS", "Rai Play", "https://www.raiplay.it/serie")]))
    [t] = enrich_links([title(id="tmdb:tv:829051", kind="tv")], http.make_session(), NAMES)
    assert t.sources[0].url == "https://www.raiplay.it/serie"


@responses.activate
def test_justwatch_down_keeps_catalog():
    for _ in range(6):
        responses.post(GQL, status=503)
    [t] = enrich_links([title()], http.make_session(), NAMES)
    assert t.sources[0].url == "https://www.themoviedb.org/x"


def test_non_tmdb_titles_not_queried():
    t = title(id="ia:x")
    assert enrich_links([t], None, NAMES) == [t]


@responses.activate
def test_platform_matched_by_name_ignoring_spaces_not_by_prefix():
    reply(node(829051, web=[("ADS", "Rai Play Sound", "https://sound"), ("FREE", "Plex", "https://watch.plex.tv/movie/p")]))
    [t] = enrich_links([title(platforms=("raiplay", "plex"))], http.make_session(), NAMES)
    assert [s.url for s in t.sources] == ["https://www.themoviedb.org/x", "https://watch.plex.tv/movie/p"]
