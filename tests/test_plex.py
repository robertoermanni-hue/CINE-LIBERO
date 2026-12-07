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
from redazione.plex import _match, _names  # noqa: E402


def T(title, original=None, year=None, runtime=None):
    return Title(id="tmdb:movie:1", kind="movie", title=title, year=year, directors=[], countries=[],
                 runtime_min=runtime, genres=[], subject="", subject_source="", original_title=original)


def md(title, year, slug, minutes=None):
    return {"title": title, "year": year, "slug": slug, **({"duration": minutes * 60000} if minutes else {})}


def test_parte_dopo_i_due_punti():
    t = T("L'attacco nazista", "Why We Fight: The Nazis Strike", 1943, 41)
    assert "nazis strike" in _names(t)
    assert _match(t, [md("The Nazis Strike", 1943, "the-nazis-strike-1943", 41)])["slug"] == "the-nazis-strike-1943"


def test_titolo_tradotto_primo_risultato_anno_e_durata():
    t = T("La storia di Qiu Ju", "秋菊打官司", 1992, 100)
    assert _match(t, [md("The Story of Qiu Ju", 1992, "the-story-of-qiu-ju-1992", 101)])
    assert _match(t, [md("The Story of Qiu Ju", 1992, "the-story-of-qiu-ju-1992", 130)]) is None  # durata diversa
    assert _match(t, [md("L.A. Confidential", 1997, "l-a-confidential-1997", 100)]) is None  # anno diverso


def test_titolo_inglese_non_usa_il_primo_risultato():
    t = T("Into Nature's Wild", "Into Nature's Wild", 2020, 40)
    assert _match(t, [md("Into America's Wild", 2020, "into-americas-wild-2020", 40)]) is None


def test_slug_e_anno_vicino_con_durata():
    assert _match(T("Padre", "Padre", 2016), [md("Father", 2016, "padre-2016")])
    t = T("Werner We Love You", "Werner We Love You", 2017, 80)
    assert _match(t, [md("Werner We Love You", 2021, "werner-we-love-you-2021", 81)])
    assert _match(t, [md("Werner We Love You", 2021, "werner-we-love-you-2021")]) is None  # senza durata: no
