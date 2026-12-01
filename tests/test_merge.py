from redazione.merge import merge, normalize
from redazione.models import Source, Title


def src(platform, start, url=None):
    return Source(platform=platform, family="direct" if platform == "archive" else "platform",
                  url=url or f"https://{platform}/x", start_s=start, ads="none", login=False,
                  lang="", subs=[], downloadable=False)


def t(id, title, year, sources, directors=(), original=None, subject="s"):
    return Title(id=id, kind="movie", title=title, year=year, directors=list(directors), countries=[],
                 runtime_min=None, genres=["Poliziesco"], subject=subject, subject_source="tmdb-it",
                 sources=sources, original_title=original)


def test_normalize_drops_articles_accents_punctuation():
    assert normalize("Third Man, The") == normalize("The Third Man") == "third man"
    assert normalize("L'Été meurtrier") == "ete meurtrier"


def test_same_film_from_tmdb_and_archive_becomes_one():
    tm = t("tmdb:movie:1", "Il terzo uomo", 1949, [src("raiplay", 10)], ["Carol Reed"], original="The Third Man")
    ia = t("ia:third", "Third Man, The", 1950, [src("archive", 2)])
    [m] = merge([tm, ia], [])
    assert m.id == "tmdb:movie:1" and m.title == "Il terzo uomo"
    assert [s.platform for s in m.sources] == ["archive", "raiplay"]


def test_different_films_same_title_different_year_not_merged():
    a = t("tmdb:movie:1", "Detour", 1945, [src("raiplay", 10)])
    b = t("ia:detour92", "Detour", 1992, [src("archive", 2)])
    assert len(merge([a, b], [])) == 2


def test_duplicate_ids_and_sources_collapsed():
    a = t("tmdb:movie:1", "A", 1960, [src("raiplay", 10)])
    b = t("tmdb:movie:1", "A", 1960, [src("raiplay", 10)])
    [m] = merge([a, b], [])
    assert len(m.sources) == 1


def test_favorites_first_then_fastest_then_newest():
    slow = t("tmdb:movie:1", "Lento", 1980, [src("raiplay", 10)])
    fast = t("tmdb:movie:2", "Veloce", 1950, [src("archive", 2)])
    fav = t("tmdb:movie:3", "Preferito", 1970, [src("mediaset", 12)], ["Élio Petri"])
    out = merge([slow, fast, fav], ["Elio Petri"])
    assert [x.title for x in out] == ["Preferito", "Veloce", "Lento"]
    assert out[0].favorite is True and out[1].favorite is False


def test_archive_subject_used_when_tmdb_subject_empty():
    tm = t("tmdb:movie:1", "Detour", 1945, [src("raiplay", 10)], subject="")
    ia = t("ia:detour", "Detour", 1945, [src("archive", 2)], subject="Un pianista in autostop.")
    ia.subject_source = "archive"
    [m] = merge([tm, ia], [])
    assert m.subject == "Un pianista in autostop."
    assert m.subject_source == "archive"


def test_merge_of_4000_titles_is_fast():
    import time
    many = [t(f"tmdb:movie:{i}", f"Film numero {i}", 1950 + i % 50, [src("raiplay", 10)]) for i in range(4000)]
    start = time.monotonic()
    assert len(merge(many, [])) == 4000
    assert time.monotonic() - start < 2


def test_priority_actor_beats_favorite_director():
    a = t("tmdb:movie:1", "Regista preferito", 2000, [src("archive", 2)], ["Jim Jarmusch"])
    b = t("tmdb:movie:2", "Attore prioritario", 1970, [src("raiplay", 10)])
    b.cast = ["Gian María Volonté"]
    c = t("tmdb:movie:3", "Attore preferito", 1980, [src("raiplay", 10)])
    c.cast = ["Meryl Streep"]
    out = merge([a, b, c], ["Jim Jarmusch"], attori=["Meryl Streep"], prioritari=["Gian Maria Volonté"])
    assert [x.title for x in out] == ["Attore prioritario", "Regista preferito", "Attore preferito"]
    assert [x.priority for x in out] == [2, 1, 1]
    assert all(x.favorite for x in out)


def test_duplicate_keeps_union_of_collections():
    a = t("tmdb:movie:1", "La città incantata", 2001, [src("raiplay", 10)])
    b = t("tmdb:movie:1", "La città incantata", 2001, [src("raiplay", 10)])
    b.collections = ["Studio Ghibli"]
    [m] = merge([a, b], [])
    assert m.collections == ["Studio Ghibli"]
