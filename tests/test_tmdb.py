import logging

import pytest
import responses

from redazione import http
from redazione.config import Config, GenreRule, PlatformInfo
from redazione.tmdb import API, Tmdb

CFG = Config(
    registi=[],
    generi={"Poliziesco": GenreRule([80], [80], []), "Drammatico": GenreRule([18], [18], []),
            "Spy story": GenreRule([], [], ["spy"])},
    piattaforme={"raiplay": PlatformInfo("RaiPlay", [222], 10, "breaks", True, "x"),
                 "pluto": PlatformInfo("Pluto TV", [300], 6, "breaks", False, "y")},
)


def movie(overview="Un commissario uccide l'amante.", providers=None, title="Indagine"):
    return {
        "id": 1, "title": title, "original_title": "Indagine originale", "release_date": "1970-02-09", "runtime": 115,
        "overview": overview, "genres": [{"id": 80, "name": "Crime"}, {"id": 18, "name": "Drama"}],
        "production_countries": [{"iso_3166_1": "IT"}],
        "credits": {"crew": [{"job": "Director", "name": "Elio Petri"}, {"job": "Writer", "name": "Ugo Pirro"}]},
        "keywords": {"keywords": [{"id": 9, "name": "spy"}]},
        "watch/providers": {"results": {"IT": providers if providers is not None else {
            "link": "https://www.themoviedb.org/movie/1/watch?locale=IT",
            "flatrate": [{"provider_id": 8, "provider_name": "Netflix"}],
            "ads": [{"provider_id": 300, "provider_name": "Pluto TV"}],
            "free": [{"provider_id": 222, "provider_name": "Rai Play"}],
        }}},
    }


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(http, "BACKOFF", 0)


def client():
    return Tmdb("TOKEN", http.make_session())


@responses.activate
def test_title_builds_sources_only_free_and_ads():
    responses.get(f"{API}/movie/1", json=movie())
    t = client().title("movie", 1, CFG)
    assert t.id == "tmdb:movie:1"
    assert {s.platform for s in t.sources} == {"raiplay", "pluto"}
    rai = next(s for s in t.sources if s.platform == "raiplay")
    assert (rai.start_s, rai.ads, rai.login, rai.family) == (10, "breaks", True, "platform")
    assert rai.query == "Indagine"
    assert t.directors == ["Elio Petri"]
    assert t.original_title == "Indagine originale"
    assert t.year == 1970 and t.runtime_min == 115 and t.countries == ["IT"]
    assert set(t.genres) == {"Poliziesco", "Drammatico", "Spy story"}
    assert t.subject_source == "tmdb-it"
    assert responses.calls[0].request.headers["Authorization"] == "Bearer TOKEN"


@responses.activate
def test_title_falls_back_to_english_overview():
    responses.get(f"{API}/movie/1", json=movie(overview=""))
    responses.get(f"{API}/movie/1", json={"overview": "A police chief kills his mistress."})
    t = client().title("movie", 1, CFG)
    assert t.subject == "A police chief kills his mistress."
    assert t.subject_source == "tmdb-en"
    assert "en-US" in responses.calls[1].request.url


@responses.activate
def test_title_none_when_only_rent():
    responses.get(f"{API}/movie/1", json=movie(providers={
        "link": "l", "rent": [{"provider_id": 2, "provider_name": "Apple TV"}]}))
    assert client().title("movie", 1, CFG) is None


@responses.activate
def test_unknown_free_provider_kept_with_defaults():
    responses.get(f"{API}/movie/1", json=movie(providers={
        "link": "l", "free": [{"provider_id": 999, "provider_name": "Cineteca Nuova"}]}))
    s = client().title("movie", 1, CFG).sources[0]
    assert s.platform == "tmdb-999"
    assert s.start_s == 15 and s.ads == "breaks"


@responses.activate
def test_director_not_found_returns_empty_and_warns(caplog):
    responses.get(f"{API}/search/person", json={"results": []})
    with caplog.at_level(logging.WARNING):
        assert client().director_titles("Regista Inesistente") == []
    assert "Regista Inesistente" in caplog.text


@responses.activate
def test_director_titles_only_directing_jobs():
    responses.get(f"{API}/search/person", json={"results": [{"id": 5, "known_for_department": "Directing"}]})
    responses.get(f"{API}/person/5/movie_credits", json={"crew": [
        {"id": 1, "job": "Director"}, {"id": 2, "job": "Screenplay"}, {"id": 3, "job": "Director"}]})
    assert client().director_titles("Elio Petri") == [1, 3]


@responses.activate
def test_discover_uses_free_ads_and_region_IT():
    responses.get(f"{API}/discover/movie", json={"results": [{"id": 7}, {"id": 8}], "total_pages": 1})
    ids = client().discover("movie", GenreRule([80, 18], [], []))
    assert ids == [7, 8]
    url = responses.calls[0].request.url
    assert "watch_region=IT" in url
    assert "with_watch_monetization_types=free%7Cads" in url
    assert "with_genres=80%7C18" in url


@responses.activate
def test_discover_resolves_keywords():
    responses.get(f"{API}/search/keyword", json={"results": [{"id": 4, "name": "spy"}]})
    responses.get(f"{API}/discover/tv", json={"results": [{"id": 70}], "total_pages": 1})
    assert client().discover("tv", GenreRule([], [], ["spy"])) == [70]
    assert "with_keywords=4" in responses.calls[1].request.url


@responses.activate
def test_unknown_provider_names_are_remembered():
    responses.get(f"{API}/movie/1", json=movie(providers={
        "link": "l", "free": [{"provider_id": 999, "provider_name": "Cineteca Nuova"}]}))
    c = client()
    c.title("movie", 1, CFG)
    assert c.seen_providers == {"tmdb-999": "Cineteca Nuova"}


@responses.activate
def test_excluded_paid_provider_dropped():
    cfg = Config(registi=[], generi=CFG.generi, piattaforme=CFG.piattaforme, escluse_tmdb=[119])
    responses.get(f"{API}/movie/1", json=movie(providers={
        "link": "l", "ads": [{"provider_id": 119, "provider_name": "Amazon Prime Video"}]}))
    assert client().title("movie", 1, cfg) is None


@responses.activate
def test_discover_also_searches_italian_titles():
    responses.get(f"{API}/discover/movie", json={"results": [{"id": 7}], "total_pages": 1})
    responses.get(f"{API}/discover/movie", json={"results": [{"id": 9}], "total_pages": 1})
    assert client().discover("movie", GenreRule([80], [], [])) == [7, 9]
    assert "with_origin_country=IT" in responses.calls[1].request.url


@responses.activate
def test_title_has_top_cast():
    m = movie()
    m["credits"]["cast"] = [{"name": f"Attore {i}", "order": i} for i in range(10)]
    responses.get(f"{API}/movie/1", json=m)
    assert client().title("movie", 1, CFG).cast == [f"Attore {i}" for i in range(6)]


@responses.activate
def test_actor_titles_from_cast_credits():
    responses.get(f"{API}/search/person", json={"results": [{"id": 6, "known_for_department": "Acting"}]})
    responses.get(f"{API}/person/6/movie_credits", json={"cast": [{"id": 11}, {"id": 12}, {"id": 11}],
                                                         "crew": [{"id": 99, "job": "Director"}]})
    assert client().actor_titles("Gian Maria Volonté") == [11, 12]
