"""Evidence retrieval: Wikipedia candidates -> BM25 + BGE-M3 (fused) -> reranker.

For each claim:
1. Build search queries. English and Hinglish claims search English Wikipedia
   with their content words (names stay in Latin). Hindi claims, and Hinglish
   claims after transliteration, also search Hindi Wikipedia.
2. Fetch the top pages and cut them into passages (about 3 sentences, overlapping).
3. BM25 (keywords) narrows them to 24 candidates. BGE-M3 (meaning, works
   across languages) ranks the same 24. Reciprocal rank fusion merges the two
   rankings: score = sum of 1 / (60 + rank).
4. The bge-reranker-v2-m3 cross-encoder reads claim + passage together and
   picks the top 3.

Every step is swappable for ablations (no dense, no reranker, no transliteration).
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from functools import lru_cache

from .lang import detect, tokens
from .lexicon import ENGLISH_STOP, HINDI_ROMAN, HINDI_STOP

EMBED_MODEL = "BAAI/bge-m3"
RERANK_MODEL = "BAAI/bge-reranker-v2-m3"
RRF_K = 60


@dataclass
class Passage:
    text: str
    title: str
    lang: str
    url: str
    scores: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


# ------------------------------------------------------------------ queries

def content_words(text: str) -> list[str]:
    out = []
    for t in tokens(text):
        low = t.lower()
        if low in ENGLISH_STOP or low in HINDI_ROMAN or t in HINDI_STOP:
            continue
        if len(t) < 2 and not t.isdigit():
            continue
        out.append(t)
    return out


def build_queries(claim_text: str, devanagari: str | None = None) -> list[tuple[str, str]]:
    """[(lang, query)] for one claim. `devanagari` is the transliterated Hinglish claim, if any."""
    lang = detect(claim_text).lang
    latin = [w for w in content_words(claim_text) if w[0].isascii()]
    deva = [w for w in content_words(devanagari or claim_text) if not w[0].isascii()]
    queries: list[tuple[str, str]] = []
    if latin:
        queries.append(("en", " ".join(latin[:10])))
    if lang in ("hi", "hinglish") and (deva or latin):
        queries.append(("hi", " ".join((deva + latin)[:10])))
    return queries


# ----------------------------------------------------------------- passages

_SENT = re.compile(r"(?<=[.!?।])\s+")


def split_passages(text: str, size: int = 3, stride: int = 2, max_chars: int = 60000) -> list[str]:
    text = re.sub(r"\n=+ .*? =+\n", "\n", text[:max_chars])  # drop section headings
    out: list[str] = []
    for para in [p.strip() for p in text.split("\n") if len(p.strip()) > 40]:
        sents = [s for s in _SENT.split(para) if s.strip()]
        starts = list(range(0, max(len(sents) - size, 0) + 1, stride))
        if starts[-1] + size < len(sents):  # make sure the last sentences are covered too
            starts.append(len(sents) - size)
        out += [" ".join(sents[i : i + size]) for i in starts]
    return out


def _bm25_tokens(text: str) -> list[str]:
    return [t.lower() for t in tokens(text) if t.lower() not in ENGLISH_STOP and t not in HINDI_STOP]


# ------------------------------------------------------------------- models

@lru_cache(maxsize=1)
def embedder():
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer(EMBED_MODEL, device="cpu")
    model.max_seq_length = 256  # passages are ~100 tokens; BGE-M3's default 8192 only wastes time on CPU
    return model


_EMB_CACHE: dict[str, "object"] = {}


def embed(texts: list[str]):
    """Embed with a per-process cache: claims from one answer often hit the same pages."""
    import numpy as np

    todo = [t for t in dict.fromkeys(texts) if t not in _EMB_CACHE]
    if todo:
        for t, v in zip(todo, embedder().encode(todo, normalize_embeddings=True, batch_size=16)):
            _EMB_CACHE[t] = v
        if len(_EMB_CACHE) > 20_000:
            _EMB_CACHE.clear()
    return np.stack([_EMB_CACHE[t] for t in texts])


@lru_cache(maxsize=1)
def reranker():
    from sentence_transformers import CrossEncoder

    return CrossEncoder(RERANK_MODEL, device="cpu", max_length=320)


# ------------------------------------------------------------------ ranking

def rrf(rankings: list[list[int]], k: int = RRF_K) -> dict[int, float]:
    scores: dict[int, float] = {}
    for ranking in rankings:
        for rank, idx in enumerate(ranking):
            scores[idx] = scores.get(idx, 0.0) + 1.0 / (k + rank + 1)
    return scores


def rank_passages(query_texts: list[str], passages: list[Passage], *, bm25_k: int = 24, top_k: int = 3,
                  use_dense: bool = True, use_rerank: bool = True) -> list[Passage]:
    if not passages:
        return []
    # BM25+ rather than classic BM25 (Okapi): Okapi's idf is log((N-n+0.5)/(n+0.5)), which is 0 or negative
    # when a word appears in half the passages or more, so on short pages every score can collapse to 0.
    from rank_bm25 import BM25Plus

    bm25 = BM25Plus([_bm25_tokens(p.text) or ["_"] for p in passages])
    q_tokens = [t for q in query_texts for t in _bm25_tokens(q)]
    bm = bm25.get_scores(q_tokens)
    cand = sorted(range(len(passages)), key=lambda i: -bm[i])[:bm25_k]
    bm_rank = cand[:]
    for i in cand:
        passages[i].scores["bm25"] = round(float(bm[i]), 3)

    fused_order = bm_rank
    if use_dense:
        q = embed(query_texts)
        p = embed([passages[i].text for i in cand])
        sim = (q @ p.T).max(axis=0)
        dense_rank = [cand[j] for j in sorted(range(len(cand)), key=lambda j: -sim[j])]
        for j, i in enumerate(cand):
            passages[i].scores["dense"] = round(float(sim[j]), 3)
        fused = rrf([bm_rank, dense_rank])
        fused_order = sorted(fused, key=lambda i: -fused[i])
        for i in cand:
            passages[i].scores["rrf"] = round(fused[i], 5)

    shortlist = fused_order[: max(top_k * 2, 8)]
    if use_rerank:
        pairs = [(query_texts[0], passages[i].text) for i in shortlist]
        rr = reranker().predict(pairs, batch_size=8)
        for i, s in zip(shortlist, rr):
            passages[i].scores["rerank"] = round(float(s), 4)
        shortlist = [i for _, i in sorted(zip(rr, shortlist), key=lambda x: -x[0])]
    return [passages[i] for i in shortlist[:top_k]]


# ------------------------------------------------------------------ facade

class Retriever:
    def __init__(self, wiki=None, pages_per_query: int = 3, **rank_opts):
        from .wiki import Wiki

        self.wiki = wiki or Wiki()
        self.pages_per_query = pages_per_query
        self.rank_opts = rank_opts

    def search(self, query: str, lang: str) -> list[str]:
        """Wikipedia search needs every word to match, so one odd word ("instalments") can return nothing.
        Relax step by step: full query -> names and numbers only -> first three words."""
        words = query.split()
        names = [w for w in words if w[0].isupper() or w[0].isdigit() or not w.isascii()]
        for q in dict.fromkeys([query, " ".join(names), " ".join(words[:3])]):
            if q.strip():
                titles = self.wiki.search(q, lang, self.pages_per_query)
                if titles:
                    return titles
        return []

    def candidates(self, claim_text: str, devanagari: str | None = None) -> list[Passage]:
        seen: set[tuple[str, str]] = set()
        passages: list[Passage] = []
        for lang, query in build_queries(claim_text, devanagari):
            titles = [t for t in self.search(query, lang) if (lang, t) not in seen]
            seen.update((lang, t) for t in titles)
            for title, text in self.wiki.extracts(titles, lang).items():
                url = self.wiki.url(title, lang)
                passages += [Passage(p, title, lang, url) for p in split_passages(text)]
        return passages

    def __call__(self, claim_text: str, devanagari: str | None = None, top_k: int = 3) -> list[Passage]:
        queries = [claim_text] + ([devanagari] if devanagari and devanagari != claim_text else [])
        return rank_passages(queries, self.candidates(claim_text, devanagari), top_k=top_k, **self.rank_opts)
