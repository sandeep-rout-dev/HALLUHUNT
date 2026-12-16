"""Polite Wikipedia client: search + plain-text extracts, with a disk cache.

- Uses the MediaWiki API (not page scraping), as Wikimedia asks.
- User-Agent carries the contact from HALLUHUNT_CONTACT (read from .env).
- Responses are cached for 30 days under ~/.cache/halluhunt (outside the repo
  and OneDrive). The cache is a private working copy used for processing;
  results only ever keep short snippets plus the link (Rule 7).
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import httpx

from halluhunt.config import wikipedia_contact

CACHE_DIR = Path(os.environ.get("HALLUHUNT_CACHE", Path.home() / ".cache" / "halluhunt" / "wiki"))
TTL_SECONDS = 30 * 24 * 3600


def user_agent() -> str:
    contact = wikipedia_contact()
    if not contact:
        raise RuntimeError("Set HALLUHUNT_CONTACT in HALLUHUNT/.env (Wikipedia requires contact info in the User-Agent).")
    return f"HalluHunt/0.1 ({contact}) evidence-retrieval"


class Wiki:
    def __init__(self, client: httpx.Client | None = None, cache_dir: Path = CACHE_DIR):
        self.client = client or httpx.Client(timeout=20, headers={"User-Agent": user_agent()})
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._last = 0.0
        self.backoff = 1.0

    def _get(self, lang: str, params: dict) -> dict:
        key = hashlib.sha256(json.dumps([lang, params], sort_keys=True).encode()).hexdigest()
        path = self.cache_dir / f"{key}.json"
        if path.exists() and time.time() - path.stat().st_mtime < TTL_SECONDS:
            return json.loads(path.read_text(encoding="utf-8"))
        wait = 0.1 - (time.time() - self._last)  # at most ~10 requests per second, serially
        if wait > 0:
            time.sleep(wait)
        resp = self._request(lang, {"format": "json", "formatversion": "2", **params})
        data = resp.json()
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data

    def _request(self, lang: str, params: dict, attempts: int = 4) -> httpx.Response:
        """GET with retries: one dropped connection or a busy server must not lose the whole check."""
        for attempt in range(attempts):
            try:
                resp = self.client.get(f"https://{lang}.wikipedia.org/w/api.php", params=params)
                self._last = time.time()
                if resp.status_code != 429 and resp.status_code < 500:
                    resp.raise_for_status()
                    return resp
                error: Exception = httpx.HTTPStatusError(f"HTTP {resp.status_code}", request=resp.request, response=resp)
            except httpx.TransportError as exc:
                error = exc
            if attempt < attempts - 1:
                time.sleep(self.backoff * 2**attempt)  # 1, 2, 4 seconds
        raise error

    def search(self, query: str, lang: str = "en", limit: int = 4) -> list[str]:
        if not query.strip():
            return []
        data = self._get(lang, {"action": "query", "list": "search", "srsearch": query, "srlimit": limit,
                                "srprop": ""})
        return [hit["title"] for hit in data.get("query", {}).get("search", [])]

    def first_existing(self, titles: list[str], lang: str = "en") -> tuple[str, str] | None:
        """(title as given, article title) for the first of `titles` that exists, redirects followed. One request."""
        if not titles:
            return None
        q = self._get(lang, {"action": "query", "redirects": "1", "titles": "|".join(titles[:50])}).get("query", {})
        rename = {n["from"]: n["to"] for n in q.get("normalized", [])}
        redirect = {r["from"]: r["to"] for r in q.get("redirects", [])}
        real = {p["title"] for p in q.get("pages", []) if not p.get("missing") and not p.get("invalid")}
        for t in titles:
            final = rename.get(t, t)
            final = redirect.get(final, final)
            if final in real:
                return t, final
        return None

    def counterpart(self, title: str, lang: str, to: str) -> str | None:
        """The same article in another language's Wikipedia, if there is one."""
        pages = self._get(lang, {"action": "query", "prop": "langlinks", "lllang": to, "redirects": "1",
                                 "titles": title}).get("query", {}).get("pages", [])
        return next((link["title"] for p in pages for link in p.get("langlinks", [])), None)

    def extracts(self, titles: list[str], lang: str = "en") -> dict[str, str]:
        """Plain text of each page (TextExtracts allows one full extract per request)."""
        out: dict[str, str] = {}
        for title in titles:
            data = self._get(lang, {"action": "query", "prop": "extracts", "explaintext": "1", "redirects": "1",
                                    "titles": title})
            for page in data.get("query", {}).get("pages", []):
                if page.get("extract"):
                    out[page["title"]] = page["extract"]
        return out

    @staticmethod
    def url(title: str, lang: str = "en") -> str:
        from urllib.parse import quote

        return f"https://{lang}.wikipedia.org/wiki/{quote(title.replace(' ', '_'), safe='(),_-')}"
