from redazione.lingue import fill_languages
from redazione.models import Source, Title


def T(platform, lang="", audio=None, orig="ja"):
    s = Source(platform, "platform", "u", 8, "breaks", False, lang, [], False, audio=audio or [])
    return Title(id="tmdb:movie:1", kind="movie", title="x", year=None, directors=[], countries=[], runtime_min=None,
                 genres=[], subject="", subject_source="", orig_lang=orig, sources=[s])


def test_regole():
    [a, b, c, d, e] = fill_languages([T("raiplay"), T("plex"), T("archive", lang="en"), T("plex", orig="it"),
                                      T("rakuten", audio=["en", "it"])])
    assert a.sources[0].audio == ["it"]
    assert b.sources[0].audio == []
    assert c.sources[0].audio == ["en"]
    assert d.sources[0].audio == ["it"]
    assert e.sources[0].audio == ["en", "it"]
