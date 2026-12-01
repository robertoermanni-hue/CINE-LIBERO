import pytest
import requests
import responses

from redazione import http


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(http, "BACKOFF", 0)


@responses.activate
def test_retry_after_429_then_success():
    url = "https://api.example/x"
    responses.get(url, status=429)
    responses.get(url, json={"ok": 1})
    assert http.get_json(http.make_session(), url) == {"ok": 1}


@responses.activate
def test_three_503_raise():
    url = "https://api.example/y"
    for _ in range(4):
        responses.get(url, status=503)
    with pytest.raises(requests.RequestException):
        http.get_json(http.make_session(), url)
