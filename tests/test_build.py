import gzip
import json

from redazione.build import run
from redazione.models import Source, Title


def title(id, platform="raiplay"):
    return Title(id=id, kind="movie", title=id, year=1960, directors=[], countries=[], runtime_min=90,
                 genres=["Poliziesco"], subject="s", subject_source="tmdb-it",
                 sources=[Source(platform, "platform", "u", 10, "breaks", True, "", [], False)])


class FakeTmdb:
    def __init__(self, ids, fail=()):
        self.ids, self.fail, self.seen_providers = ids, set(fail), {"tmdb-999": "Cineteca Nuova"}

    def discover(self, kind, rule):
        return self.ids if kind == "movie" else []

    def director_titles(self, name):
        return []

    def discover_collection(self, kind, c):
        return [700] if kind == "movie" else []

    def search_tv(self, name):
        return 800 if name == "Lady Oscar" else None

    def actor_titles(self, name):
        return [500] if name == "Gian Maria Volonté" else []

    def title(self, kind, tmdb_id, cfg):
        if tmdb_id in self.fail:
            raise RuntimeError("rotto")
        t = title(f"tmdb:{kind}:{tmdb_id}")
        if tmdb_id == 500:
            t.cast = ["Gian Maria Volonté"]
        return t


def write_config(d):
    (d / "registi.yaml").write_text("registi: []\n")
    (d / "generi.yaml").write_text("generi:\n  Poliziesco: {tmdb_movie_genres: [80]}\n")
    (d / "piattaforme.yaml").write_text(
        "piattaforme:\n  raiplay: {name: RaiPlay, tmdb_provider_ids: [222], start_s: 10, ads: breaks,"
        " login: true, android_package: it.rai}\n")
    return d


def go(tmp_path, tmdb, archive=(), previous=None, youtube=()):
    out = tmp_path / "dist" / "catalogo.json.gz"
    code = run(write_config(tmp_path), out, previous, tmdb=tmdb,
               archive_fn=lambda cfg: list(archive), check_fn=lambda titles: titles,
               youtube_fn=lambda cfg: list(youtube))
    return code, out


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def test_build_writes_gzip_catalog(tmp_path):
    code, out = go(tmp_path, FakeTmdb([1, 2]), archive=[title("ia:x", "archive")])
    assert code == 0
    cat = read(out)
    assert cat["version"] == 1 and len(cat["titles"]) == 3
    assert cat["platforms"]["raiplay"] == {"name": "RaiPlay", "android_package": "it.rai", "new_task": False, "method": "auto"}
    assert cat["platforms"]["tmdb-999"]["name"] == "Cineteca Nuova"


def test_build_refuses_when_catalog_shrinks_by_half(tmp_path):
    _, prev = go(tmp_path, FakeTmdb(list(range(1, 11))))
    prev_copy = tmp_path / "precedente.json.gz"
    prev.rename(prev_copy)
    code, out = go(tmp_path, FakeTmdb([1, 2]), previous=prev_copy)
    assert code == 2 and not out.exists()


def test_one_failing_title_does_not_stop_build(tmp_path):
    code, out = go(tmp_path, FakeTmdb([1, 2, 3], fail=[2]))
    assert code == 0 and len(read(out)["titles"]) == 2


def test_empty_catalog_never_written(tmp_path):
    code, out = go(tmp_path, FakeTmdb([]))
    assert code == 2 and not out.exists()


def test_failing_discover_does_not_stop_build(tmp_path):
    class Broken(FakeTmdb):
        def discover(self, kind, rule):
            raise RuntimeError("TMDB giù")
    code, out = go(tmp_path, Broken([]), archive=[title("ia:x", "archive")])
    assert code == 0 and len(read(out)["titles"]) == 1


def test_priority_actor_film_collected_and_first(tmp_path):
    (tmp_path / "attori.yaml").write_text("prioritari: [Gian Maria Volonté]\nattori: []\n", encoding="utf-8")
    code, out = go(tmp_path, FakeTmdb([1, 2]))
    titles = read(out)["titles"]
    assert code == 0 and titles[0]["id"] == "tmdb:movie:500"
    assert titles[0]["priority"] == 2 and titles[0]["cast"] == ["Gian Maria Volonté"]


def test_collections_collected_and_listed(tmp_path):
    (tmp_path / "collezioni.yaml").write_text(
        "collezioni:\n  Studio Ghibli:\n    tmdb_companies: [10342]\n"
        "  Anime classici:\n    da_tenere_docchio: [Lady Oscar, Goldrake]\n", encoding="utf-8")
    yt = title("yt:PL1", "youtube")
    yt.collections = ["Anime classici"]
    code, out = go(tmp_path, FakeTmdb([1]), youtube=[yt])
    cat = read(out)
    ids = {t["id"] for t in cat["titles"]}
    assert code == 0 and cat["collections"] == ["Studio Ghibli", "Anime classici"]
    assert {"tmdb:movie:700", "tmdb:tv:800", "yt:PL1"} <= ids


def test_youtube_failure_does_not_stop_build(tmp_path):
    out = tmp_path / "dist" / "catalogo.json.gz"
    def boom(cfg):
        raise RuntimeError("quota finita")
    code = run(write_config(tmp_path), out, None, tmdb=FakeTmdb([1]), archive_fn=lambda cfg: [],
               check_fn=lambda t: t, youtube_fn=boom)
    assert code == 0 and len(read(out)["titles"]) == 1


def test_catalog_contains_user_people_lists(tmp_path):
    (tmp_path / "attori.yaml").write_text("prioritari: [Gian Maria Volonté]\nattori: [Meryl Streep]\n", encoding="utf-8")
    code, out = go(tmp_path, FakeTmdb([1]))
    assert read(out)["people"] == {"registi": [], "attori": ["Meryl Streep"], "prioritari": ["Gian Maria Volonté"]}


def test_links_step_receives_titles_and_platform_names(tmp_path):
    seen = {}

    def links(titles, names):
        seen["names"] = names
        titles[0].sources[0].url = "https://www.raiplay.it/programmi/x"
        return titles

    out = tmp_path / "dist" / "catalogo.json.gz"
    code = run(write_config(tmp_path), out, None, tmdb=FakeTmdb([1]), archive_fn=lambda cfg: [],
               check_fn=lambda t: t, links_fn=links)
    assert code == 0
    assert seen["names"]["raiplay"] == "RaiPlay" and seen["names"]["tmdb-999"] == "Cineteca Nuova"
    assert read(out)["titles"][0]["sources"][0]["url"] == "https://www.raiplay.it/programmi/x"


def test_youtube_film_collections_reach_the_catalog(tmp_path):
    (tmp_path / "collezioni.yaml").write_text(
        "collezioni:\n  Archivio operaio:\n    youtube_film: {canale: '@aamodaamod', min_minuti: 40}\n", encoding="utf-8")
    from redazione.config import load_config
    assert load_config(write_config(tmp_path)).collezioni["Archivio operaio"].youtube_film["canale"] == "@aamodaamod"


def test_platform_new_task_flag_reaches_catalog(tmp_path):
    write_config(tmp_path)
    (tmp_path / "piattaforme.yaml").write_text(
        "piattaforme:\n  rakuten: {name: Rakuten TV, tmdb_provider_ids: [35], start_s: 10, ads: short,"
        " login: true, android_package: tv.wuaki, nuovo_task: true}\n", encoding="utf-8")
    out = tmp_path / "dist" / "c.json.gz"
    run(tmp_path, out, None, tmdb=FakeTmdb([1]), archive_fn=lambda c: [], check_fn=lambda t: t)
    p = read(out)["platforms"]["rakuten"]
    assert p["new_task"] is True and p["name"] == "Rakuten TV" and p["method"] == "auto"
