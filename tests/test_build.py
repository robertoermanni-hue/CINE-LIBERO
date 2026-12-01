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


def go(tmp_path, tmdb, archive=(), previous=None):
    out = tmp_path / "dist" / "catalogo.json.gz"
    code = run(write_config(tmp_path), out, previous, tmdb=tmdb,
               archive_fn=lambda cfg: list(archive), check_fn=lambda titles: titles)
    return code, out


def read(path):
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return json.load(f)


def test_build_writes_gzip_catalog(tmp_path):
    code, out = go(tmp_path, FakeTmdb([1, 2]), archive=[title("ia:x", "archive")])
    assert code == 0
    cat = read(out)
    assert cat["version"] == 1 and len(cat["titles"]) == 3
    assert cat["platforms"]["raiplay"] == {"name": "RaiPlay", "android_package": "it.rai"}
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
