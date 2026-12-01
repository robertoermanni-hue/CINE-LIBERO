from redazione.models import Catalog, Source, Title


def _title():
    src = Source(platform="raiplay", family="platform", url="https://x", start_s=10,
                 ads="breaks", login=True, lang="it", subs=[], downloadable=False, query="Film")
    return Title(id="tmdb:movie:1", kind="movie", title="Film", year=1970, directors=["Elio Petri"],
                 countries=["IT"], runtime_min=115, genres=["Poliziesco"], subject="Trama",
                 subject_source="tmdb-it", sources=[src])


def test_catalog_to_dict_has_version_and_attribution():
    d = Catalog(titles=[_title()], generated_at="2026-12-02T03:10:00Z").to_dict()
    assert d["version"] == 1
    assert d["attribution"] == "Dati: TMDB. Disponibilità: JustWatch."
    assert d["generated_at"] == "2026-12-02T03:10:00Z"
    assert d["titles"][0]["sources"][0]["ads"] == "breaks"
    assert d["titles"][0]["favorite"] is False


def test_title_default_sources_not_shared():
    a = Title(id="a", kind="movie", title="A", year=None, directors=[], countries=[], runtime_min=None,
              genres=[], subject="", subject_source="tmdb-it")
    b = Title(id="b", kind="movie", title="B", year=None, directors=[], countries=[], runtime_min=None,
              genres=[], subject="", subject_source="tmdb-it")
    a.sources.append("x")
    assert b.sources == []


def test_catalog_lists_collections_and_title_fields():
    t = _title()
    t.collections = ["Studio Ghibli"]
    t.episodes = {"from": 1, "to": 12, "total": 43}
    d = Catalog(titles=[t], generated_at="x", collections=["Studio Ghibli", "Anime classici"]).to_dict()
    assert d["collections"] == ["Studio Ghibli", "Anime classici"]
    assert d["titles"][0]["collections"] == ["Studio Ghibli"]
    assert d["titles"][0]["episodes"] == {"from": 1, "to": 12, "total": 43}
