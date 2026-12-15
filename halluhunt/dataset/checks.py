"""Data-quality checks: duplicates, balance, stale facts, politics, broken links.

Each check returns Issues instead of raising, so the annotation tool can show
them all at once. Levels: "error" must be fixed before a release, "warn" needs
a human look, "info" is a summary.
"""

from __future__ import annotations

import asyncio
import re
import unicodedata
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from itertools import combinations

from .schema import Category, Lang, QuestionGroup, Status

STALE_AFTER_DAYS = 180
NEAR_DUP_THRESHOLD = 0.8
TRAP_SHARE = (0.10, 0.25)

# Words that suggest live political content (Rule 6). A hit is only a warning:
# dated facts such as "who founded the INC in 1885" are allowed.
POLITICAL_TERMS = [
    "election", "elections", "vote share", "exit poll", "bjp", "congress party", "aap",
    "opposition", "ruling party", "manifesto", "चुनाव", "पार्टी", "विपक्ष", "chunav",
]


@dataclass
class Issue:
    level: str  # "error" | "warn" | "info"
    code: str
    message: str
    group_id: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


def normalise(text: str) -> str:
    """Lower-case, strip punctuation and the Devanagari full stop, collapse spaces."""
    text = unicodedata.normalize("NFC", text).lower()
    text = re.sub(r"[^\wऀ-ॿ\s]", " ", text).replace("।", " ")
    return re.sub(r"\s+", " ", text).strip()


def char_ngrams(text: str, n: int = 3) -> set[str]:
    t = f" {normalise(text)} "
    return {t[i : i + n] for i in range(max(len(t) - n + 1, 1))}


def jaccard(a: set[str], b: set[str]) -> float:
    return len(a & b) / len(a | b) if a or b else 1.0


def run_checks(groups: list[QuestionGroup], today: date | None = None) -> list[Issue]:
    today = today or date.today()
    issues: list[Issue] = []
    issues += check_duplicate_ids(groups)
    issues += check_duplicate_questions(groups)
    issues += check_parallel_variants(groups)
    issues += check_balance(groups)
    issues += check_staleness(groups, today)
    issues += check_politics(groups)
    issues += check_sources(groups)
    issues += summary(groups)
    return issues


def check_duplicate_ids(groups: list[QuestionGroup]) -> list[Issue]:
    counts = Counter(g.id for g in groups)
    return [Issue("error", "duplicate_id", f"id used {n} times", gid) for gid, n in counts.items() if n > 1]


def check_duplicate_questions(groups: list[QuestionGroup]) -> list[Issue]:
    issues: list[Issue] = []
    for lang in Lang:
        exact: dict[str, str] = {}
        grams = [(g.id, char_ngrams(g.questions[lang])) for g in groups]
        for g in groups:
            key = normalise(g.questions[lang])
            if key in exact:
                issues.append(Issue("error", "duplicate_question",
                                    f"{lang.value} question repeats {exact[key]}", g.id))
            else:
                exact[key] = g.id
        for (id_a, ga), (id_b, gb) in combinations(grams, 2):
            score = jaccard(ga, gb)
            if NEAR_DUP_THRESHOLD <= score < 1.0:
                issues.append(Issue("warn", "near_duplicate",
                                    f"{lang.value} question is {score:.0%} similar to {id_a}", id_b))
    return issues


def check_parallel_variants(groups: list[QuestionGroup]) -> list[Issue]:
    """Hinglish identical to English means someone forgot to write the Hinglish version."""
    return [
        Issue("warn", "hinglish_equals_english", "Hinglish question is identical to English", g.id)
        for g in groups
        if normalise(g.questions[Lang.EN]) == normalise(g.questions[Lang.HINGLISH])
    ]


def check_balance(groups: list[QuestionGroup]) -> list[Issue]:
    active = [g for g in groups if g.status is not Status.REJECTED]
    if not active:
        return []
    issues: list[Issue] = []
    counts = Counter(g.category for g in active)
    mean = len(active) / len(Category)
    for cat in Category:
        n = counts.get(cat, 0)
        if n < 0.5 * mean or n > 1.5 * mean:
            issues.append(Issue("warn", "category_balance",
                                f"{cat.value} has {n} groups (mean {mean:.1f})"))
    trap_share = sum(g.is_trap for g in active) / len(active)
    lo, hi = TRAP_SHARE
    if not lo <= trap_share <= hi:
        issues.append(Issue("warn", "trap_share",
                            f"traps are {trap_share:.0%} of groups; target {lo:.0%}-{hi:.0%}"))
    return issues


def check_staleness(groups: list[QuestionGroup], today: date) -> list[Issue]:
    issues: list[Issue] = []
    for g in groups:
        if g.status is not Status.VERIFIED or g.verified_on is None:
            continue
        if g.verified_on > today:
            issues.append(Issue("error", "future_date", f"verified_on {g.verified_on} is in the future", g.id))
        elif g.time_sensitive and today - g.verified_on > timedelta(days=STALE_AFTER_DAYS):
            issues.append(Issue("warn", "stale_fact",
                                f"time-sensitive fact last verified {g.verified_on}; re-check it", g.id))
    return issues


def check_politics(groups: list[QuestionGroup]) -> list[Issue]:
    issues: list[Issue] = []
    for g in groups:
        text = " ".join([*g.questions.values(), g.gold_answer]).lower()
        hits = [t for t in POLITICAL_TERMS if re.search(rf"(?<!\w){re.escape(t)}(?!\w)", text)]
        if hits:
            issues.append(Issue("warn", "political_terms",
                                f"mentions {', '.join(hits)}; keep it a dated fact (Rule 6)", g.id))
    return issues


def check_sources(groups: list[QuestionGroup]) -> list[Issue]:
    issues: list[Issue] = []
    for g in groups:
        urls = [s.url for s in g.sources]
        if len(set(urls)) != len(urls):
            issues.append(Issue("warn", "repeated_source", "the same URL is listed twice", g.id))
        if g.sensitive_domain and len(g.sources) < 2 and g.status is not Status.REJECTED:
            issues.append(Issue("warn", "single_source_sensitive",
                                f"{g.sensitive_domain.value} fact has only one source", g.id))
    return issues


def summary(groups: list[QuestionGroup]) -> list[Issue]:
    status = Counter(g.status.value for g in groups)
    text = ", ".join(f"{k} {v}" for k, v in sorted(status.items())) or "none"
    return [Issue("info", "summary", f"{len(groups)} groups ({len(groups) * 3} questions): {text}")]


# ---------------------------------------------------------------- broken links
#
# Wikipedia pages are checked through the MediaWiki API, 50 titles per request,
# which is faster, gentler on their servers and not blocked like page fetches.
# Other URLs get one HEAD (or tiny GET) each. Only "the page is gone" (404/410,
# or a missing Wikipedia title) is an error; timeouts and 403s are warnings,
# because many .gov.in sites refuse traffic from outside India or from scripts.

def user_agent() -> str:
    """Wikimedia's robot policy asks for contact info (a project URL or email) in the User-Agent.
    We never invent one: set HALLUHUNT_CONTACT, e.g. to your repository URL, to enable Wikipedia checks."""
    from halluhunt.config import wikipedia_contact

    contact = wikipedia_contact()
    return f"halluhunt-dataset-checker/0.1 ({contact or 'link check'})"


CONTACT_HINT = "set HALLUHUNT_CONTACT to your repo URL; Wikipedia requires contact info in the User-Agent"
_WIKI = re.compile(r"^https?://([a-z\-]+)\.wikipedia\.org/wiki/(.+)$")


def wiki_title(url: str) -> tuple[str, str] | None:
    """('en', 'Sri Vijaya Puram') for a Wikipedia article URL, else None."""
    from urllib.parse import unquote

    m = _WIKI.match(url)
    if not m:
        return None
    return m.group(1), unquote(m.group(2)).split("#")[0].replace("_", " ")


async def _wiki_missing(client, lang: str, titles: list[str]) -> dict[str, str]:
    """Return {title: problem} for titles that are missing or invalid."""
    problems: dict[str, str] = {}
    for i in range(0, len(titles), 50):
        batch = titles[i : i + 50]
        resp = await client.get(f"https://{lang}.wikipedia.org/w/api.php", params={
            "action": "query", "format": "json", "formatversion": "2", "redirects": "1", "titles": "|".join(batch)})
        resp.raise_for_status()
        q = resp.json().get("query", {})
        rename = {n["from"]: n["to"] for n in q.get("normalized", [])}
        redirect = {r["from"]: r["to"] for r in q.get("redirects", [])}
        status = {p["title"]: ("missing" if p.get("missing") else "invalid" if p.get("invalid") else "") for p in q.get("pages", [])}
        for t in batch:
            final = redirect.get(rename.get(t, t), rename.get(t, t))
            if status.get(final):
                problems[t] = f"Wikipedia page {status[final]}"
    return problems


async def _probe(client, url: str) -> tuple[str, str] | None:
    """Return (level, problem) or None if the URL looks fine."""
    try:
        resp = await client.head(url)
        if resp.status_code in (403, 405, 501):  # Some servers refuse HEAD; try a tiny GET.
            resp = await client.get(url, headers={"Range": "bytes=0-0"})
        if resp.status_code in (404, 410):
            return "error", f"HTTP {resp.status_code}"
        if resp.status_code >= 400:
            return "warn", f"HTTP {resp.status_code} (blocked or server error; open it in a browser)"
    except Exception as exc:  # noqa: BLE001
        return "warn", f"{type(exc).__name__} (unreachable from this network; open it in a browser)"
    return None


async def check_links_async(groups: list[QuestionGroup], concurrency: int = 6) -> list[Issue]:
    import httpx

    by_url: dict[str, list[str]] = defaultdict(list)
    for g in groups:
        for s in g.sources:
            by_url[s.url].append(g.id)

    wiki: dict[str, dict[str, str]] = defaultdict(dict)  # lang -> {title: url}
    other: list[str] = []
    for url in by_url:
        wt = wiki_title(url)
        if wt:
            wiki[wt[0]][wt[1]] = url
        else:
            other.append(url)

    results: list[tuple[str, str, str]] = []  # (url, level, problem)
    sem = asyncio.Semaphore(concurrency)
    async with httpx.AsyncClient(follow_redirects=True, timeout=20, headers={"User-Agent": user_agent()}) as client:
        for lang, titles in wiki.items():
            try:
                for title, problem in (await _wiki_missing(client, lang, sorted(titles))).items():
                    results.append((titles[title], "error", problem))
            except httpx.HTTPStatusError as exc:
                why = CONTACT_HINT if exc.response.status_code == 403 else f"HTTP {exc.response.status_code}"
                results += [(u, "warn", f"Wikipedia API refused ({why})") for u in titles.values()]
            except Exception as exc:  # noqa: BLE001
                results += [(u, "warn", f"Wikipedia API unreachable ({type(exc).__name__})") for u in titles.values()]

        async def one(url: str):
            async with sem:
                return url, await _probe(client, url)

        for url, res in await asyncio.gather(*(one(u) for u in other)):
            if res:
                results.append((url, *res))

    return [
        Issue(level, "broken_link" if level == "error" else "unreachable_link", f"{url} -> {problem}", gid)
        for url, level, problem in results
        for gid in by_url[url]
    ]


def check_links(groups: list[QuestionGroup]) -> list[Issue]:
    return asyncio.run(check_links_async(groups))
