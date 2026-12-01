import requests
import responses

from redazione.linkcheck import drop_dead_direct_links
from redazione.models import Source, Title


def title(id, *sources):
    return Title(id=id, kind="movie", title=id, year=1950, directors=[], countries=[], runtime_min=None,
                 genres=[], subject="", subject_source="archive", sources=list(sources))


def direct(url):
    return Source("archive", "direct", url, 2, "none", False, "", [], True)


def platform(url):
    return Source("raiplay", "platform", url, 10, "breaks", True, "", [], False)


@responses.activate
def test_dead_direct_source_removed():
    responses.head("https://ok/a.mp4", status=200)
    responses.head("https://dead/b.mp4", status=404)
    [t] = drop_dead_direct_links([title("x", direct("https://ok/a.mp4"), direct("https://dead/b.mp4"))],
                                 requests.Session())
    assert [s.url for s in t.sources] == ["https://ok/a.mp4"]


@responses.activate
def test_title_without_sources_removed():
    responses.head("https://dead/b.mp4", body=requests.ConnectionError("giù"))
    assert drop_dead_direct_links([title("x", direct("https://dead/b.mp4"))], requests.Session()) == []


@responses.activate
def test_platform_sources_untouched():
    out = drop_dead_direct_links([title("x", platform("https://raiplay/x"))], requests.Session())
    assert len(out) == 1 and len(responses.calls) == 0
