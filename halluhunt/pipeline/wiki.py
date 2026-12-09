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

CACHE_DIR = Path(os.environ.get("HALLUHUNT_CACHE", Path.home() / ".cache" / "halluhunt" / "wiki"))
TTL_SECONDS = 30 * 24 * 3600


def _load_env() -> None:
    try:
        from dotenv import load_dotenv

        load_dotenv(Path(__file__).resolve().parents[2] / ".env")
    except ImportError:
        pass


def user_agent() -> str:
    _load_env()
    contact = os.environ.get("HALLUHUNT_CONTACT", "").strip()
    if not contact:
        raise RuntimeError("Set HALLUHUNT_CONTACT in HALLUHUNT/.env (Wikipedia requires contact info in the User-Agent).")
    return f"HalluHunt/0.1 ({contact}) evidence-retrieval"


class Wiki:
    def __init__(self, client: httpx.Client | None = None, cache_dir: Path = CACHE_DIR):
        self.client = client or httpx.Client(timeout=20, headers={"User-Agent": user_agent()})
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._last = 0.0

    def _get(self, lang: str, params: dict) -> dict:
        key = hashlib.sha256(json.dumps([lang, params], sort_keys=True).encode()).hexdigest()
        path = self.cache_dir / f"{key}.json"
        if path.exists() and time.time() - path.stat().st_mtime < TTL_SECONDS:
            return json.loads(path.read_text(encoding="utf-8"))
        wait = 0.1 - (time.time() - self._last)  # at most ~10 requests per second, serially
        if wait > 0:
            time.sleep(wait)
        resp = self.client.get(f"https://{lang}.wikipedia.org/w/api.php",
                               params={"format": "json", "formatversion": "2", **params})
        self._last = time.time()
        resp.raise_for_status()
        data = resp.json()
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return data

    def search(self, query: str, lang: str = "en", limit: int = 4) -> list[str]:
        if not query.strip():
            return []
        data = self._get(lang, {"action": "query", "list": "search", "srsearch": query, "srlimit": limit,
                                "srprop": ""})
        return [hit["title"] for hit in data.get("query", {}).get("search", [])]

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
