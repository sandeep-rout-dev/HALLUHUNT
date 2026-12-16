"""Check the references in an answer: links, DOIs, arXiv papers, Indian legal sections.

Chatbots invent references that look real. Each one found gets a status:

- ok          it exists. That does NOT mean it says what the answer claims.
- not_found   it does not exist: dead link, unregistered DOI, section number past the end of the code.
- outdated    it existed but has been replaced (IPC, CrPC and Evidence Act, replaced on 1 July 2024).
- mismatch    the section exists but is about something else (BNS 302 is not murder).
- unverified  we could not tell (site blocked us, network down). Never reported as fake.
"""

from __future__ import annotations

import ipaddress
import re
import socket
from dataclasses import asdict, dataclass
from typing import Callable
from urllib.parse import quote, urljoin, urlsplit

import httpx

from .laws import CODES, LAST_ARTICLE, NEW_SECTION, OLD_NUMBER_IN_NEW_CODE, REPLACED_ON

OK, NOT_FOUND, OUTDATED, MISMATCH, UNVERIFIED = "ok", "not_found", "outdated", "mismatch", "unverified"


@dataclass
class Citation:
    kind: str  # "url" | "doi" | "arxiv" | "law"
    text: str
    start: int
    end: int
    key: str  # what is looked up: the URL, DOI, arXiv id, or "IPC:302" / "CONST:512"
    status: str = UNVERIFIED
    detail: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# ----------------------------------------------------------------- find them

_URL = re.compile(r"https?://[^\s<>\"'।]+", re.IGNORECASE)
_DOI = re.compile(r"\b10\.\d{4,9}/[^\s<>\"'।]+", re.IGNORECASE)
_ARXIV = re.compile(r"\barxiv(?:\.org/(?:abs|pdf)/|\s*:?\s*)(\d{4}\.\d{4,5})(?!\d)", re.IGNORECASE)

_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_CODE_NAMES = {
    "BNSS": r"BNSS|Bharatiya Nagarik Suraksha Sanhita|बीएनएसएस|भारतीय नागरिक सुरक्षा संहिता",
    "BNS": r"BNS|Bharatiya Nyaya Sanhita|बीएनएस|भारतीय न्याय संहिता",
    "BSA": r"BSA|Bharatiya Sakshya (?:Adhiniyam|Act)|भारतीय साक्ष्य अधिनियम",
    "IPC": r"IPC|I\.P\.C\.|Indian Penal Code|आईपीसी|भारतीय दंड संहिता",
    "CRPC": r"CrPC|Cr\.P\.C\.|(?:Code of )?Criminal Procedure Code|Code of Criminal Procedure|सीआरपीसी|दंड प्रक्रिया संहिता",
    "IEA": r"(?:Indian )?Evidence Act",
}
_ANY_CODE = "|".join(f"(?P<{k}>{v})" for k, v in _CODE_NAMES.items())
_SEC = r"(?:sections?|sec\.?|dhara|धारा)\s*"
_NUM = r"(?P<num>\d{1,4})(?:-?(?P<letter>[A-Z]{1,2}))?(?![A-Za-z\d])(?:\s?\(\w{1,3}\))*"
_EDGE_L, _EDGE_R = r"(?<![A-Za-z\u0900-\u097F])", r"(?![A-Za-z\u0900-\u0963\u0966-\u097F])"
# "Section 302 of the IPC", "धारा 302 आईपीसी"
_SEC_FIRST = re.compile(rf"{_EDGE_L}{_SEC}{_NUM},?\s*(?:of\s+)?(?:the\s+)?(?:{_ANY_CODE}){_EDGE_R}", re.IGNORECASE)
# "IPC Section 302", "IPC ki dhara 302", "आईपीसी की धारा 302"
_CODE_FIRST = re.compile(rf"{_EDGE_L}(?:{_ANY_CODE}){_EDGE_R}(?:\s+(?:ki|ke|की|के))?,?\s*{_SEC}{_NUM}", re.IGNORECASE)
# "IPC 302". Three digits at most, so the year in "Bharatiya Nyaya Sanhita 2023" is not read as a section.
_CODE_NUM = re.compile(
    rf"{_EDGE_L}(?:{_ANY_CODE}){_EDGE_R}\s+{_NUM.replace('{1,4}', '{1,3}')}", re.IGNORECASE)
_ARTICLE = re.compile(rf"{_EDGE_L}(?:article|art\.|anuchhed|अनुच्छेद)\s*{_NUM}", re.IGNORECASE)
_CONSTITUTION = re.compile(r"constitution|samvidhan|संविधान", re.IGNORECASE)


def find_citations(text: str) -> list[Citation]:
    found: list[Citation] = []

    def add(kind: str, m: re.Match, key: str, end: int | None = None) -> None:
        end = m.end() if end is None else end
        if not any(c.start < end and m.start() < c.end for c in found):  # skip overlaps
            found.append(Citation(kind, text[m.start():end], m.start(), end, key))

    for m in _ARXIV.finditer(text):
        add("arxiv", m, m.group(1))
    for m in _DOI.finditer(text):
        doi = _trim(m.group())
        add("doi", m, doi, m.start() + len(doi))
    for m in _URL.finditer(text):
        url = _trim(m.group())
        # A doi.org or arxiv.org link is the same reference as the id inside it.
        inner = [c for c in found if m.start() <= c.start < m.end()]
        if inner:
            inner[0].text, inner[0].start, inner[0].end = url, m.start(), m.start() + len(url)
        else:
            add("url", m, url, m.start() + len(url))

    plain = text.translate(_DIGITS)  # same length, so positions still match
    for pattern in (_SEC_FIRST, _CODE_FIRST, _CODE_NUM):
        for m in pattern.finditer(plain):
            code = next(k for k in _CODE_NAMES if m.group(k))
            add("law", m, f"{code}:{m.group('num')}{(m.group('letter') or '').upper()}")
    if _CONSTITUTION.search(text):
        for m in _ARTICLE.finditer(plain):
            add("law", m, f"CONST:{m.group('num')}{(m.group('letter') or '').upper()}")
    return sorted(found, key=lambda c: c.start)


def _trim(s: str) -> str:
    s = s.rstrip(".,;:!?*_")
    while s.endswith(")") and s.count("(") < s.count(")"):  # "(see https://x.org/a)" but keep "Goa_(state)"
        s = s[:-1].rstrip(".,;:!?")
    return s.rstrip("]}")


# -------------------------------------------------------------- legal sections

_HISTORICAL = re.compile(
    r"\b(?:was|were|former(?:ly)?|old|erstwhile|previous(?:ly)?|earlier|until|before|repealed|replaced|"
    r"pehle|purana|purani|purane|tha|thi)\b|पहले|पुरान[ाीे]|निरस्त|था|थी|थे",
    re.IGNORECASE,
)


def check_law(key: str, sentence: str = "") -> tuple[str, str]:
    code_key, section = key.split(":")
    base = int(re.match(r"\d+", section).group())
    if code_key == "CONST":
        if base > LAST_ARTICLE or base == 0:
            return NOT_FOUND, f"The Constitution of India has no Article {section}; its numbering ends at {LAST_ARTICLE}."
        return OK, f"Article {base} is within the Constitution's numbering."
    code = CODES[code_key]
    if base > code.sections or base == 0:
        return NOT_FOUND, f"The {code.name} has no Section {section}; it has {code.sections} sections."
    if code.replaced_by:
        new = CODES[code.replaced_by]
        hit = NEW_SECTION[code_key].get(section)
        where = f" Section {section} ({hit[1]}) is now {new.short} Section {hit[0]}." if hit else ""
        msg = f"The {code.name} was replaced by the {new.name} ({new.short}) on {REPLACED_ON}.{where}"
        if _HISTORICAL.search(sentence):
            return OK, msg
        return OUTDATED, msg + " The old code still applies to offences committed before that date."
    swapped = OLD_NUMBER_IN_NEW_CODE.get((code_key, section))
    if swapped and re.search(swapped[0], sentence, re.IGNORECASE):
        return MISMATCH, (f"Section {section} is the old code's number for this. "
                          f"In the {code.short} it is Section {swapped[1]}.")
    return OK, f"Section {base} is within the {code.name}'s {code.sections} sections."


# ------------------------------------------------------------- online lookups

class Online:
    """Looks up links and papers. One request per reference, results kept for the life of the object."""

    def __init__(self, client: httpx.Client | None = None, resolve: Callable = socket.getaddrinfo):
        if client is None:
            from .wiki import user_agent

            client = httpx.Client(timeout=15, headers={"User-Agent": user_agent()})
        self.client, self.resolve = client, resolve
        self._seen: dict[tuple[str, str], tuple[str, str]] = {}

    def check(self, kind: str, key: str) -> tuple[str, str]:
        if (kind, key) not in self._seen:
            try:
                result = getattr(self, kind)(key)
            except (httpx.HTTPError, httpx.InvalidURL, OSError, ValueError) as exc:
                return UNVERIFIED, f"Could not be checked ({type(exc).__name__})."  # not remembered: try again later
            self._seen[(kind, key)] = result
        return self._seen[(kind, key)]

    def doi(self, doi: str) -> tuple[str, str]:
        r = self.client.get(f"https://doi.org/api/handles/{quote(doi, safe='/')}")
        code = r.json().get("responseCode")
        if code == 100:
            return NOT_FOUND, "This DOI is not registered, so no such paper exists under it."
        if code != 1:
            return UNVERIFIED, "The DOI registry gave no clear answer."
        meta = self.client.get(f"https://api.crossref.org/works/{quote(doi, safe='/')}")
        title = (meta.json()["message"].get("title") or [""])[0] if meta.status_code == 200 else ""
        return OK, f"Registered DOI{f', titled “{title}”' if title else ''}."

    def arxiv(self, arxiv_id: str) -> tuple[str, str]:
        r = self.client.get("https://export.arxiv.org/api/query", params={"id_list": arxiv_id})
        r.raise_for_status()
        entry = re.search(r"<entry>.*?<title>(.*?)</title>", r.text, re.DOTALL)
        if not entry or entry.group(1).strip() == "Error":
            return NOT_FOUND, "arXiv has no paper with this number."
        return OK, f"arXiv paper titled “{' '.join(entry.group(1).split())}”."

    def url(self, url: str) -> tuple[str, str]:
        for _ in range(6):  # follow redirects by hand so every hop gets the safety check
            host = urlsplit(url).hostname
            if not host:
                return NOT_FOUND, "Not a valid web address."
            problem = self._unsafe_or_missing(host)
            if problem:
                return problem
            r = self.client.head(url, follow_redirects=False)
            if r.status_code in (403, 405, 501):
                with self.client.stream("GET", url, follow_redirects=False) as g:  # headers only, body never read
                    r = g
            if r.is_redirect:
                url = urljoin(url, r.headers["location"])
                continue
            if r.status_code in (404, 410):
                return NOT_FOUND, f"The page does not exist (HTTP {r.status_code})."
            if r.status_code >= 400:
                return UNVERIFIED, f"The site did not let us check (HTTP {r.status_code})."
            return OK, "The page exists. We did not check that it says what the answer claims."
        return UNVERIFIED, "Too many redirects."

    def _unsafe_or_missing(self, host: str) -> tuple[str, str] | None:
        try:
            addresses = {a[4][0] for a in self.resolve(host, None)}
        except (socket.gaierror, UnicodeError):
            try:  # is the domain missing, or is our own network down?
                self.resolve("doi.org", None)
            except OSError:
                return UNVERIFIED, "Could not be checked (no network)."
            return NOT_FOUND, f"The website {host} does not exist."
        # Never let a pasted link make our server call itself or a private network.
        if any(not ipaddress.ip_address(a.split("%")[0]).is_global for a in addresses):
            return UNVERIFIED, "Private or local addresses are not checked."
        return None


def check_citations(text: str, online: Online | None = None) -> list[Citation]:
    """Find and check every reference. Without `online`, links and papers stay "unverified"."""
    from .claims import split_sentences

    citations = find_citations(text)
    sentences = split_sentences(text) if citations else []
    for c in citations:
        if c.kind == "law":
            sent = next((s.text for s in sentences if s.start <= c.start < s.end), "")
            c.status, c.detail = check_law(c.key, sent)
        elif online:
            c.status, c.detail = online.check(c.kind, c.key)
    return citations
