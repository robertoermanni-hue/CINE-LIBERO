import pytest
import responses

from redazione import http
from redazione.archive import METADATA, SEARCH, archive_titles
from redazione.config import Config, GenreRule

CFG = Config(registi=[], piattaforme={},
             generi={"Poliziesco": GenreRule([80], [80], []), "Drammatico": GenreRule([18], [18], [])})
GB = 1024 ** 3


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(http, "BACKOFF", 0)


def search(*docs):
    responses.get(SEARCH, json={"response": {"numFound": len(docs), "docs": list(docs)}})


def meta(ident, files, **md):
    responses.get(f"{METADATA}/{ident}", json={"metadata": {"identifier": ident, **md}, "files": files})


@responses.activate
def test_item_without_mp4_is_skipped():
    search({"identifier": "a", "title": "A", "year": "1945", "subject": "film noir"})
    meta("a", [{"name": "a.ogv", "size": "100"}])
    assert archive_titles(http.make_session(), CFG) == []


@responses.activate
def test_picks_largest_mp4_under_4gb():
    search({"identifier": "detour", "title": "Detour", "year": "1945", "subject": ["Film Noir", "drama"]})
    meta("detour", [{"name": "small.mp4", "size": "1000"}, {"name": "big.mp4", "size": str(2 * GB)},
                    {"name": "huge.mp4", "size": str(5 * GB)}],
         description="A pianist hitchhikes to Hollywood and meets trouble.", runtime="1:07:43",
         director="Edgar G. Ulmer", language="eng")
    [t] = archive_titles(http.make_session(), CFG)
    s = t.sources[0]
    assert s.url == "https://archive.org/download/detour/big.mp4"
    assert (s.platform, s.family, s.ads, s.login, s.downloadable) == ("archive", "direct", "none", False, True)
    assert t.id == "ia:detour" and t.year == 1945 and t.runtime_min == 67
    assert t.directors == ["Edgar G. Ulmer"]
    assert t.subject_source == "archive"
    assert s.lang == "en"


@responses.activate
def test_maps_subjects_to_genres():
    search({"identifier": "b", "title": "B", "year": 1950, "subject": "film noir; Crime"})
    meta("b", [{"name": "b.mp4", "size": "10"}])
    [t] = archive_titles(http.make_session(), CFG)
    assert t.genres == ["Poliziesco"]


@responses.activate
def test_item_without_any_known_genre_skipped():
    search({"identifier": "c", "title": "C", "year": 1930, "subject": "cartoon"})
    meta("c", [{"name": "c.mp4", "size": "10"}])
    assert archive_titles(http.make_session(), CFG) == []


@responses.activate
def test_filename_with_spaces_is_url_quoted():
    search({"identifier": "d", "title": "D", "year": 1950, "subject": "crime"})
    meta("d", [{"name": "Il mio film (1950).mp4", "size": "10"}])
    [t] = archive_titles(http.make_session(), CFG)
    assert t.sources[0].url == "https://archive.org/download/d/Il%20mio%20film%20%281950%29.mp4"


@responses.activate
def test_recent_film_without_free_license_skipped():
    search({"identifier": "blue", "title": "Blue Ruin", "year": 2013, "subject": "crime"})
    meta("blue", [{"name": "b.mp4", "size": "10"}])
    assert archive_titles(http.make_session(), CFG) == []


@responses.activate
def test_recent_film_with_self_declared_license_skipped():
    search({"identifier": "pd", "title": "PD", "year": 1990, "subject": "documentary crime"})
    meta("pd", [{"name": "p.mp4", "size": "10"}],
         licenseurl="http://creativecommons.org/publicdomain/mark/1.0/")
    assert archive_titles(http.make_session(), CFG) == []


@responses.activate
def test_film_up_to_1963_kept_without_license():
    search({"identifier": "old", "title": "Old", "year": 1963, "subject": "crime"})
    meta("old", [{"name": "o.mp4", "size": "10"}])
    assert len(archive_titles(http.make_session(), CFG)) == 1


@responses.activate
def test_film_without_year_skipped():
    search({"identifier": "ny", "title": "No year", "subject": "crime"})
    meta("ny", [{"name": "n.mp4", "size": "10"}])
    assert archive_titles(http.make_session(), CFG) == []


@responses.activate
def test_year_in_title_wins_over_upload_year():
    search({"identifier": "cb", "title": "The Mystery Of Chess Boxing (1979)", "year": 1950, "subject": "crime"})
    meta("cb", [{"name": "c.mp4", "size": "10"}])
    assert archive_titles(http.make_session(), CFG) == []


@responses.activate
def test_foreign_language_film_after_1930_skipped():
    search({"identifier": "ratas", "title": "Las Ratas (1963)", "year": 1963, "subject": "drama"})
    meta("ratas", [{"name": "r.mp4", "size": "10"}], language="spa")
    assert archive_titles(http.make_session(), CFG) == []


@responses.activate
def test_foreign_language_film_up_to_1930_kept():
    search({"identifier": "m", "title": "M", "year": 1930, "subject": "crime"})
    meta("m", [{"name": "m.mp4", "size": "10"}], language="ger")
    assert len(archive_titles(http.make_session(), CFG)) == 1


@responses.activate
def test_unmapped_foreign_language_counts_as_foreign():
    search({"identifier": "pt", "title": "Filme", "year": 1950, "subject": "drama"})
    meta("pt", [{"name": "p.mp4", "size": "10"}], language="Portuguese")
    assert archive_titles(http.make_session(), CFG) == []


@responses.activate
def test_archive_collection_cartoons_without_genre_and_with_year_rule():
    from redazione.archive import archive_collection
    search({"identifier": "popeye1938", "title": "Popeye - Mutiny Ain't Nice (1938)", "year": 1938, "subject": "cartoon"},
           {"identifier": "modern", "title": "Cartone recente (1999)", "year": 1999, "subject": "cartoon"})
    meta("popeye1938", [{"name": "p.mp4", "size": "10"}], runtime="00:06:30")
    meta("modern", [{"name": "m.mp4", "size": "10"}])
    out = archive_collection(http.make_session(), {"query": "collection:classic_cartoons", "max_items": 50},
                             "Cartoni classici (pubblico dominio)")
    assert [t.id for t in out] == ["ia:popeye1938"]
    t = out[0]
    assert t.collections == ["Cartoni classici (pubblico dominio)"] and t.year == 1938
    assert t.sources[0].family == "direct"


def test_archive_all_adds_collections(monkeypatch):
    from redazione import archive
    from redazione.config import Collection
    monkeypatch.setattr(archive, "archive_titles", lambda s, cfg, n: ["film"])
    monkeypatch.setattr(archive, "archive_collection", lambda s, c, name: [f"{name}:{c['query']}"])
    cfg = Config(registi=[], piattaforme={}, generi={}, collezioni={
        "Cartoni": Collection(name="Cartoni", archive={"query": "collection:classic_cartoons"}),
        "Altro": Collection(name="Altro")})
    assert archive.archive_all(None, cfg, 10) == ["film", "Cartoni:collection:classic_cartoons"]


def test_subtitle_files_language_from_name_and_default():
    from redazione.archive import subtitle_files
    files = [{"name": "Detour_ita.srt"}, {"name": "Detour.en.vtt"}, {"name": "Detour.srt"},
             {"name": "Detour - Français.srt"}, {"name": "Detour.mp4"}]
    subs = subtitle_files("detour", files, "en")
    assert subs["it"] == "https://archive.org/download/detour/Detour_ita.srt"
    assert subs["en"] == "https://archive.org/download/detour/Detour.srt"  # .srt preferito al .vtt
    assert subs["fr"].endswith("Fran%C3%A7ais.srt")
    assert set(subs) == {"it", "en", "fr"}


@responses.activate
def test_archive_title_carries_subtitle_files():
    search({"identifier": "detour", "title": "Detour", "year": "1945", "subject": "film noir"})
    meta("detour", [{"name": "detour.mp4", "size": "1000"}, {"name": "detour_italian.srt", "size": "50"}],
         language="eng")
    [t] = archive_titles(http.make_session(), CFG)
    assert t.sources[0].subs == ["it"]
    assert t.sources[0].sub_files == {"it": "https://archive.org/download/detour/detour_italian.srt"}


def test_query_parentheses_are_balanced():
    from redazione.archive import QUERY
    depth = 0
    for ch in QUERY:
        depth += {"(": 1, ")": -1}.get(ch, 0)
        assert depth >= 0
    assert depth == 0 and '"science fiction"' in QUERY
