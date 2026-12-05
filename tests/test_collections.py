from redazione.collections import matches
from redazione.config import Collection

GHIBLI = Collection(name="Studio Ghibli", tmdb_companies=[10342], persone=["Hayao Miyazaki"])
ANIME = Collection(name="Anime classici", generi_tmdb=[16], paese_origine="JP", anno_max=1995,
                   includi_sempre=["Gundam"])


def m(c, **kw):
    base = dict(title="X", year=2000, companies=[], genre_ids=[], countries=[], people=[], keywords=[])
    return matches(c, **{**base, **kw})


def test_studio_matches():
    assert m(GHIBLI, companies=[10342])


def test_person_matches_ignoring_accents():
    assert m(GHIBLI, people=["Hayao Miyazaki"]) and not m(GHIBLI, people=["Mamoru Oshii"])


def test_japanese_animation_1978_is_classic():
    assert m(ANIME, genre_ids=[16, 10759], countries=["JP"], year=1978)


def test_japanese_animation_2010_is_not_classic():
    assert not m(ANIME, genre_ids=[16], countries=["JP"], year=2010)


def test_gundam_always_included():
    assert m(ANIME, title="Mobile Suit Gundam SEED", year=2002)


def test_american_animation_1978_not_classic():
    assert not m(ANIME, genre_ids=[16], countries=["US"], year=1978)


SHERLOCK = Collection(name="Sherlock Holmes", keywords=["sherlock holmes"], includi_sempre=["Sherlock"])


def test_keyword_matches_even_if_title_does_not_say_it():
    assert m(SHERLOCK, title="Vestito per uccidere", keywords=["Sherlock Holmes", "london"])


def test_unrelated_keywords_do_not_match():
    assert not m(SHERLOCK, title="Il padrino", keywords=["mafia"])


SERIE = Collection(name="Cartoni classici in serie", generi_tmdb=[16], anno_max=1995, solo_serie=True)


def test_series_only_collection_rejects_movies():
    assert m(SERIE, genre_ids=[16], year=1980, kind="tv")
    assert not m(SERIE, genre_ids=[16], year=1980, kind="movie")
