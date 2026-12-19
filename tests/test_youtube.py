import pytest
import responses

from redazione import http
from redazione.youtube import API, episode_number, youtube_titles


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(http, "BACKOFF", 0)


def test_episode_number_patterns():
    assert episode_number("Mobile Suit Gundam SEED - Episode 12 [ITA SUB]") == 12
    assert episode_number("機動戦士ガンダム 第3話") == 3
    assert episode_number("Gundam #07 L'attacco") == 7
    assert episode_number("Trailer ufficiale") is None


def setup_channel(videos, status=None, pl_title="Mobile Suit Gundam SEED [ITA SUB]"):
    """videos: list of (video_id, title). status: dict video_id -> (privacy, region_blocked)"""
    status = status or {}
    responses.get(f"{API}/channels", json={"items": [{"id": "UC1"}]})
    responses.get(f"{API}/playlists", json={"items": [{"id": "PL1", "snippet": {
        "title": pl_title, "description": "La guerra tra Naturali e Coordinatori."},
        "contentDetails": {"itemCount": len(videos)}}]})
    responses.get(f"{API}/playlistItems", json={"items": [
        {"snippet": {"title": t}, "contentDetails": {"videoId": v}} for v, t in videos]})
    items = []
    for v, _ in videos:
        privacy, blocked = status.get(v, ("public", False))
        cd = {"regionRestriction": {"blocked": ["IT"]}} if blocked else {}
        items.append({"id": v, "status": {"privacyStatus": privacy, "embeddable": True}, "contentDetails": cd})
    responses.get(f"{API}/videos", json={"items": items})


def eps(*numbers):
    return [(f"v{n}", f"Gundam SEED - Episode {n}") for n in numbers]


def run():
    return youtube_titles(http.make_session(), "KEY", "@GUNDAMINFO", "Anime classici")


@responses.activate
def test_complete_playlist_becomes_series_card():
    setup_channel(eps(1, 2, 3, 4))
    [t] = run()
    assert t.id == "yt:PL1" and t.kind == "tv" and t.collections == ["Anime classici"]
    assert t.episodes == {"from": 1, "to": 4, "total": None}
    s = t.sources[0]
    assert s.platform == "youtube" and s.url == "https://www.youtube.com/playlist?list=PL1"
    assert s.subs == ["it"]
    assert t.subject.startswith("La guerra")


@responses.activate
def test_gap_in_middle_keeps_only_first_block():
    setup_channel(eps(1, 2, 3, 5, 6))
    assert run()[0].episodes["to"] == 3


@responses.activate
def test_playlist_without_episode_one_skipped():
    setup_channel(eps(2, 3, 4, 5))
    assert run() == []


@responses.activate
def test_private_and_region_blocked_videos_do_not_count():
    setup_channel(eps(1, 2, 3, 4, 5), status={"v3": ("private", False), "v4": ("public", True)})
    assert run() == []  # restano 1-2: meno di 3 episodi


@responses.activate
def test_unknown_handle_returns_empty():
    responses.get(f"{API}/channels", json={"items": []})
    assert run() == []


@responses.activate
def test_non_latin_playlist_title_skipped():
    setup_channel(eps(1, 2, 3), pl_title="기동전사 건담 SEED ECLIPSE")
    assert run() == []


@responses.activate
def test_excluded_words_skip_playlist():
    setup_channel(eps(1, 2, 3), pl_title="Explore the Universal Century for 60 seconds")
    assert youtube_titles(http.make_session(), "KEY", "@GUNDAMINFO", "Anime classici",
                          exclude=["60 seconds"]) == []


@responses.activate
def test_w_subtitles_marked_multilanguage():
    setup_channel(eps(1, 2, 3), pl_title="After War Gundam X(w/subtitles)")
    assert run()[0].sources[0].subs == ["multi"]


from redazione.youtube import youtube_films


def setup_uploads(videos):
    """videos: list of (id, title, minutes, lang, blocked)"""
    responses.get(f"{API}/channels", json={"items": [{"id": "UC9", "contentDetails": {"relatedPlaylists": {"uploads": "UU9"}}}]})
    responses.get(f"{API}/playlistItems", json={"items": [{"contentDetails": {"videoId": v[0]}} for v in videos]})
    responses.get(f"{API}/videos", json={"items": [{
        "id": v, "snippet": {"title": t, "description": "Un'inchiesta sulle fabbriche.", "defaultAudioLanguage": lang},
        "status": {"privacyStatus": "public", "embeddable": True},
        "contentDetails": {"duration": f"PT{m // 60}H{m % 60}M", **({"regionRestriction": {"blocked": ["IT"]}} if b else {})}}
        for v, t, m, lang, b in videos]})


@responses.activate
def test_full_films_only_long_visible_and_language():
    setup_uploads([("a", "Trevico-Torino (1973) | AAMOD", 100, "it", False),
                   ("b", "Spezzone", 5, "it", False),
                   ("c", "Film bloccato (1960)", 90, "it", True),
                   ("d", "Filme dublado (1980)", 95, "pt", False)])
    [t] = youtube_films(http.make_session(), "KEY", {"canale": "@aamodaamod", "min_minuti": 40, "lingua": "it"}, "Archivio operaio")
    assert t.id == "yt:v:a" and t.kind == "movie" and t.title == "Trevico-Torino" and t.year == 1973
    assert t.runtime_min == 100 and t.collections == ["Archivio operaio"]
    s = t.sources[0]
    assert s.platform == "youtube" and s.url == "https://www.youtube.com/watch?v=a" and s.lang == "it"


@responses.activate
def test_without_language_filter_keeps_all_languages():
    setup_uploads([("a", "The Red Tent (1969) - Mikhail Kalatozov | Drama | Mosfilm 4K", 120, "en", False),
                   ("d", "La Tierra (1973) | Mosfilm", 95, "es", False)])
    out = youtube_films(http.make_session(), "KEY", {"canale": "@mosfilm_eng", "min_minuti": 60}, "Mosfilm")
    assert [t.title for t in out] == ["The Red Tent", "La Tierra"]


@responses.activate
def test_video_without_declared_language_is_kept_with_filter():
    setup_uploads([("a", "Un film italiano (1965)", 95, "", False), ("d", "Filme (1980)", 95, "pt", False)])
    out = youtube_films(http.make_session(), "KEY", {"canale": "@filmandclips", "min_minuti": 60, "lingua": "it"}, "F&C")
    assert [t.id for t in out] == ["yt:v:a"]


def test_clean_title_keeps_numbers_and_dashes():
    from redazione.youtube import _clean_title
    assert _clean_title("2001: Odissea nello spazio (1968) | Film&Clips") == ("2001: Odissea nello spazio", 1968)
    assert _clean_title("Mission: Impossible - Fallout (2018) | Trailer") == ("Mission: Impossible - Fallout", 2018)
    assert _clean_title("The Red Tent (1969) — Kalatozov | Mosfilm 4K") == ("The Red Tent", 1969)
    assert _clean_title("Senza anno") == ("Senza anno", None)


@responses.activate
def test_excluded_words_and_max_duration():
    setup_uploads([("a", "Candidato per un assassinio (1969) | Film Completo in Italiano | Eu", 87, "it", False),
                   ("b", "Warm Bedroom Rain Ambience at Night", 225, "it", False),
                   ("c", "Cambio de sexo - Película Completa", 98, "it", False)])
    cfg = {"canale": "@filmandclips", "min_minuti": 60, "max_minuti": 200, "lingua": "it",
           "escludi": ["película", "ambience"]}
    out = youtube_films(http.make_session(), "KEY", cfg, "F&C")
    assert [(t.title, t.year) for t in out] == [("Candidato per un assassinio", 1969)]


def test_clean_title_without_year_drops_channel_tail():
    from redazione.youtube import _clean_title
    assert _clean_title("Fango sulla metropoli | Film Completo in Italiano") == ("Fango sulla metropoli", None)


def test_collection_with_several_film_channels(monkeypatch):
    from redazione import youtube
    from redazione.config import Collection, Config
    seen = []
    monkeypatch.setattr(youtube, "youtube_films", lambda s, k, cfg, name, caps=None: seen.append((cfg["canale"], name)) or [])
    cfg = Config(registi=[], generi={}, piattaforme={}, collezioni={"Cartoni": Collection(
        name="Cartoni", youtube_film=[{"canale": "@pinkpanther"}, {"canale": "@pingu"}])})
    youtube.collection_youtube_titles(None, "KEY", cfg)
    assert seen == [("@pinkpanther", "Cartoni"), ("@pingu", "Cartoni")]


@responses.activate
def test_channel_caption_tracks_become_subtitles_and_use_cache():
    from redazione.youtube import Captions
    responses.get(f"{API}/channels", json={"items": [{"id": "UC9", "contentDetails": {"relatedPlaylists": {"uploads": "UU9"}}}]})
    responses.get(f"{API}/playlistItems", json={"items": [{"contentDetails": {"videoId": v}} for v in "abc"]})
    responses.get(f"{API}/videos", json={"items": [{
        "id": v, "snippet": {"title": f"Film {v} (1960)", "defaultAudioLanguage": "ru"},
        "status": {"privacyStatus": "public"},
        "contentDetails": {"duration": "PT1H30M", "caption": cap}} for v, cap in
        [("a", "true"), ("b", "false"), ("c", "true")]]})
    responses.get(f"{API}/captions", json={"items": [
        {"snippet": {"language": "it", "trackKind": "standard"}},
        {"snippet": {"language": "en-GB", "trackKind": "standard"}},
        {"snippet": {"language": "ru", "trackKind": "asr"}}]})
    caps = Captions(http.make_session(), "KEY", known={"c": ["fr"]})
    a, b, c = youtube_films(http.make_session(), "KEY", {"canale": "@mosfilm_eng", "min_minuti": 60}, "Mosfilm", caps)
    assert a.sources[0].subs == ["en", "it"] and a.sources[0].yt_caps == ["en", "it"]  # le automatiche no
    assert b.sources[0].subs == [] and b.sources[0].yt_caps == []
    assert c.sources[0].subs == ["fr"]  # dal catalogo di ieri, senza chiamare l'API
    assert sum("/captions" in call.request.url for call in responses.calls) == 1


def test_caption_budget_exhausted_means_unknown():
    from redazione.youtube import Captions
    caps = Captions(None, "KEY", budget=0)
    assert caps.langs("x", True) is None and caps.langs("y", False) == []


def test_known_captions_read_from_previous_catalog(tmp_path):
    import gzip, json
    from redazione.youtube import known_captions
    p = tmp_path / "ieri.json.gz"
    with gzip.open(p, "wt") as f:
        json.dump({"titles": [{"id": "tmdb:1", "sources": [
            {"url": "https://www.youtube.com/watch?v=abc", "yt_caps": ["it"]},
            {"url": "https://www.youtube.com/watch?v=new", "yt_caps": None}]}]}, f)
    assert known_captions(p) == {"abc": ["it"]}
    assert known_captions(tmp_path / "manca.json.gz") == {}


def test_clean_title_drops_full_movie_suffix():
    from redazione.youtube import _clean_title
    assert _clean_title("Due sporche carogne - Film completo/Full movie") == ("Due sporche carogne", None)
    assert _clean_title("La mortadella - Film completo") == ("La mortadella", None)
    assert _clean_title("La corsa della lepre attraverso i campi - Film intero/Full movie")[0] == \
        "La corsa della lepre attraverso i campi"
    assert _clean_title("Monicelli - La versione di Mario - Film completo/Full movie")[0] == \
        "Monicelli - La versione di Mario"


@responses.activate
def test_channel_audio_default_for_undeclared_videos():
    setup_uploads([("a", "La Noia (1963)", 100, "", False), ("b", "Altro (1970)", 100, "en", False)])
    a, b = youtube_films(http.make_session(), "KEY", {"canale": "@cgentertainment", "min_minuti": 60, "audio": "it"}, "CG")
    assert a.sources[0].lang == "it" and b.sources[0].lang == "en"


def test_failed_channel_reuses_yesterdays_cards(monkeypatch, tmp_path):
    import gzip, json
    from redazione import youtube
    from redazione.config import Collection, Config
    p = tmp_path / "ieri.json.gz"
    with gzip.open(p, "wt") as f:
        json.dump({"titles": [
            {"id": "yt:v:x", "kind": "movie", "title": "Concerto", "year": None, "directors": [], "countries": [],
             "runtime_min": 90, "genres": [], "subject": "", "subject_source": "youtube", "collections": ["Concerti"],
             "sources": [{"platform": "youtube", "family": "platform", "url": "https://www.youtube.com/watch?v=x",
                          "start_s": 5, "ads": "short", "login": False, "lang": "", "subs": [], "downloadable": False,
                          "yt_caps": ["it"], "campo_futuro": 1}]},
            {"id": "yt:v:y", "kind": "movie", "title": "Altro", "year": None, "directors": [], "countries": [],
             "runtime_min": 90, "genres": [], "subject": "", "subject_source": "youtube", "collections": ["Altra"],
             "sources": []}]}, f)

    def boom(*a, **k):
        raise RuntimeError("403 quota")
    monkeypatch.setattr(youtube, "youtube_films", boom)
    cfg = Config(registi=[], generi={}, piattaforme={}, collezioni={"Concerti": Collection(
        name="Concerti", youtube_film={"canale": "@arteconcert"})})
    [t] = youtube.collection_youtube_titles(None, "KEY", cfg, p)
    assert t.id == "yt:v:x" and t.sources[0].yt_caps == ["it"] and t.collections == ["Concerti"]


def test_caption_error_stops_further_calls():
    from redazione.youtube import Captions

    class Boom:
        def get(self, *a, **k):
            raise RuntimeError("403")
    caps = Captions(Boom(), "KEY", budget=10)
    assert caps.langs("a", True) is None and caps.budget == 0
