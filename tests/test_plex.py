import pytest
import responses

from redazione import http, plex
from redazione.models import Source, Title

SEARCH = plex.SEARCH


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(http, "BACKOFF", 0)
    monkeypatch.setattr(plex, "PAUSE", 0)


def title(id="tmdb:movie:442370", name="Coyote", original="Coyote", year=2017, url="https://www.themoviedb.org/x", kind="movie"):
    return Title(id=id, kind=kind, title=name, original_title=original, year=year, directors=[], countries=[],
                 runtime_min=None, genres=[], subject="", subject_source="tmdb-it",
                 sources=[Source("plex", "platform", url, 8, "breaks", True, "", [], False, query=name)])


def results(*items):
    return {"MediaContainer": {"SearchResults": [{"SearchResult": [{"Metadata": {
        "title": t, "year": y, "slug": s, "type": typ}} for t, y, s, typ in items]}]}}


@responses.activate
def test_matches_title_and_year_and_builds_plex_links():
    responses.get(SEARCH, json=results(("Coyote: The Mike Plant Story", 2017, "coyote-the-mike-plant-story-2017", "movie"),
                                        ("Coyote", 2023, "coyote-2023", "movie"),
                                        ("Coyote", 2017, "coyote-2017-1", "movie")))
    [t] = plex.enrich_plex([title()], http.make_session())
    s = t.sources[0]
    assert s.url == "https://watch.plex.tv/movie/coyote-2017-1"
    assert s.deeplink_tv == "intent://watch.plex.tv/movie/coyote-2017-1#Intent;scheme=https;package=com.plexapp.android;end"
    assert s.deeplink_phone == s.deeplink_tv


@responses.activate
def test_italian_title_falls_back_to_original_title():
    responses.get(SEARCH, json=results())  # titolo italiano: niente
    responses.get(SEARCH, json=results(("The Stranger", 1946, "the-stranger-1946", "movie")))
    [t] = plex.enrich_plex([title(id="tmdb:movie:20246", name="Lo straniero", original="The Stranger", year=1946)],
                           http.make_session())
    assert t.sources[0].url == "https://watch.plex.tv/movie/the-stranger-1946"


@responses.activate
def test_no_match_leaves_source_unchanged():
    responses.get(SEARCH, json=results(("Altro film", 2017, "altro-2017", "movie")))
    [t] = plex.enrich_plex([title(original=None)], http.make_session())
    assert t.sources[0].url == "https://www.themoviedb.org/x" and t.sources[0].deeplink_tv is None


def test_justwatch_plex_links_get_explicit_plex_package_without_search():
    t = title(url="https://watch.plex.tv/movie/godsend-2004?catalog=1&utm_content=5d9f&utm_medium=deeplink")
    t.sources[0].deeplink_tv = "intent://watch.plex.tv/movie/godsend-2004?catalog=1#Intent;scheme=https;end"
    [out] = plex.enrich_plex([t], None)  # session None: nessuna ricerca
    assert out.sources[0].url == "https://watch.plex.tv/movie/godsend-2004"
    assert out.sources[0].deeplink_tv.endswith("package=com.plexapp.android;end")


@responses.activate
def test_series_use_show_path():
    responses.get(SEARCH, json=results(("Lady Oscar", 1979, "the-rose-of-versailles", "show")))
    [t] = plex.enrich_plex([title(id="tmdb:tv:1", name="Lady Oscar", original="Lady Oscar", year=1979, kind="tv")],
                           http.make_session())
    assert t.sources[0].url == "https://watch.plex.tv/show/the-rose-of-versailles"


@responses.activate
def test_plex_down_keeps_catalog():
    for _ in range(6):
        responses.get(SEARCH, status=503)
    [t] = plex.enrich_plex([title()], http.make_session())
    assert t.sources[0].url == "https://www.themoviedb.org/x"
