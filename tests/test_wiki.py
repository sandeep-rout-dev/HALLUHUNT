import httpx
import pytest

from halluhunt.pipeline.wiki import Wiki


def make_wiki(tmp_path, handler) -> Wiki:
    w = Wiki(client=httpx.Client(transport=httpx.MockTransport(handler)), cache_dir=tmp_path)
    w.backoff = 0
    return w


def test_retries_after_dropped_connection_and_busy_server(tmp_path):
    calls = []

    def handler(request):
        calls.append(request)
        if len(calls) == 1:
            raise httpx.ConnectError("getaddrinfo failed")
        if len(calls) == 2:
            return httpx.Response(503)
        return httpx.Response(200, json={"query": {"search": [{"title": "Taj Mahal"}]}})

    wiki = make_wiki(tmp_path, handler)
    assert wiki.search("Taj Mahal") == ["Taj Mahal"] and len(calls) == 3
    assert wiki.search("Taj Mahal") == ["Taj Mahal"] and len(calls) == 3  # second time from the cache


def test_gives_up_when_the_network_stays_down(tmp_path):
    def handler(request):
        raise httpx.ConnectError("down")

    with pytest.raises(httpx.ConnectError):
        make_wiki(tmp_path, handler).search("x")


def test_first_existing_prefers_longest_and_follows_redirects(tmp_path):
    body = {"query": {"redirects": [{"from": "Chilka Lake", "to": "Chilika Lake"}],
                      "pages": [{"title": "Chilka Lake Bihar", "missing": True}, {"title": "Chilika Lake"}]}}
    wiki = make_wiki(tmp_path, lambda r: httpx.Response(200, json=body))
    assert wiki.first_existing(["Chilka Lake Bihar", "Chilka Lake"]) == ("Chilka Lake", "Chilika Lake")
