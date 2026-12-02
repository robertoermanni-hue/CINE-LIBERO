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
