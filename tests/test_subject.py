from redazione.subject import shorten


def test_long_text_cut_at_word_with_ellipsis():
    out = shorten("parola " * 50)
    assert len(out) <= 160
    assert out.endswith("…")
    assert out[:-1].rstrip().endswith("parola")


def test_short_text_unchanged():
    assert shorten("Un uomo indaga.") == "Un uomo indaga."


def test_whitespace_collapsed():
    assert shorten("Un  uomo\n\n indaga. ") == "Un uomo indaga."


def test_empty_text_stays_empty():
    assert shorten("") == ""
    assert shorten(None) == ""
