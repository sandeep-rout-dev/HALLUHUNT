import socket

import httpx
import pytest

from halluhunt.pipeline.citations import (
    MISMATCH, NOT_FOUND, OK, OUTDATED, UNVERIFIED, Online, check_citations, find_citations,
)


def keys(text):
    return [(c.kind, c.key) for c in find_citations(text)]


@pytest.mark.parametrize("text, key", [
    ("Murder is punished under Section 302 of the IPC.", "IPC:302"),
    ("Murder ki saza IPC 302 mein hai.", "IPC:302"),
    ("IPC ki dhara 304B dahej ke baare mein hai.", "IPC:304B"),
    ("आईपीसी की धारा ३०२ हत्या के लिए है।", "IPC:302"),
    ("Cheating is Section 318(4) of the Bharatiya Nyaya Sanhita, 2023.", "BNS:318"),
    ("An FIR is filed under BNSS Section 173.", "BNSS:173"),
    ("Article 21A of the Constitution covers education.", "CONST:21A"),
])
def test_finds_legal_references(text, key):
    assert keys(text) == [("law", key)]


def test_a_code_s_year_is_not_a_section():
    assert keys("The Bharatiya Nyaya Sanhita 2023 replaced the Indian Penal Code 1860.") == []


def test_article_needs_the_constitution():
    assert keys("Article 512 of the magazine was good.") == []


def test_links_dois_and_spans():
    text = "See https://example.org/a_(b), doi 10.1038/s41586-024-07421-0. Also (https://arxiv.org/abs/2303.08896)."
    found = find_citations(text)
    assert [(c.kind, c.key) for c in found] == [
        ("url", "https://example.org/a_(b)"), ("doi", "10.1038/s41586-024-07421-0"), ("arxiv", "2303.08896")]
    assert all(text[c.start:c.end] == c.text for c in found)
    assert found[2].text == "https://arxiv.org/abs/2303.08896"


def status(text, online=None):
    return [(c.status, c.detail) for c in check_citations(text, online)]


def test_law_statuses():
    (s, d), = status("Murder is punished under IPC Section 302.")
    assert s == OUTDATED and "BNS Section 103(1)" in d and "before that date" in d
    assert status("Until 2024, murder was punished under IPC Section 302.")[0][0] == OK
    assert status("Murder is punished under BNS Section 103.")[0][0] == OK
    assert status("See BNS Section 420.")[0][0] == NOT_FOUND
    (s, d), = status("Article 512 of the Constitution of India protects privacy.")
    assert s == NOT_FOUND and "395" in d
    # A section we have no confirmed mapping for: say it is outdated, don't guess the new number.
    (s, d), = status("IPC Section 377 applies.")
    assert s == OUTDATED and "is now" not in d


def test_new_code_with_the_old_number():
    (s, d), = status("Murder is punished under BNS Section 302.")
    assert s == MISMATCH and "103(1)" in d
    assert status("BNS Section 302 covers words that hurt religious feelings.")[0][0] == OK


def resolver(table):
    def resolve(host, port):
        if host not in table:
            raise socket.gaierror("unknown host")
        return [(None, None, None, "", (table[host], 0))]
    return resolve


def online(handler, table=None):
    table = table if table is not None else {"example.org": "93.184.216.34", "doi.org": "104.26.8.237"}
    return Online(httpx.Client(transport=httpx.MockTransport(handler)), resolver(table))


def test_url_statuses():
    pages = {"/ok": 200, "/gone": 404, "/blocked": 403, "/busy": 503}
    o = online(lambda r: httpx.Response(pages[r.url.path]))
    assert [o.check("url", f"https://example.org{p}")[0] for p in pages] == [OK, NOT_FOUND, UNVERIFIED, UNVERIFIED]
    assert o.check("url", "https://made-up-site.example/x")[0] == NOT_FOUND


def test_network_down_is_never_called_fake():
    o = online(lambda r: httpx.Response(200), table={})
    assert o.check("url", "https://example.org/x")[0] == UNVERIFIED


def test_private_addresses_are_never_requested():
    def handler(request):
        if request.url.host == "example.org":
            return httpx.Response(302, headers={"location": "http://intranet.example/admin"})
        raise AssertionError("must not be requested")

    o = online(handler, {"example.org": "93.184.216.34", "intranet.example": "192.168.1.1", "doi.org": "1.1.1.1"})
    assert o.check("url", "https://example.org/x")[0] == UNVERIFIED
    assert o.check("url", "http://intranet.example/")[0] == UNVERIFIED


def test_doi_and_arxiv():
    def handler(r):
        if "handles/10.1/real" in str(r.url) or "handles/10.1000/real" in str(r.url):
            return httpx.Response(200, json={"responseCode": 1})
        if "handles" in str(r.url):
            return httpx.Response(404, json={"responseCode": 100})
        if "crossref" in r.url.host:
            return httpx.Response(200, json={"message": {"title": ["A Real Paper"]}})
        entry = "<entry><title>SelfCheckGPT</title></entry>" if "2303.08896" in str(r.url) else ""
        return httpx.Response(200, text=f"<feed>{entry}</feed>")

    o = online(handler)
    assert o.check("doi", "10.1000/real") == (OK, "Registered DOI, titled “A Real Paper”.")
    assert o.check("doi", "10.1000/fake")[0] == NOT_FOUND
    assert "SelfCheckGPT" in o.check("arxiv", "2303.08896")[1]
    assert o.check("arxiv", "2303.99999")[0] == NOT_FOUND
