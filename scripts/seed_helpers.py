"""Tiny helpers that keep the seed drafts short. See seed_drafts.py."""

from __future__ import annotations

from collections import defaultdict
from urllib.parse import quote

DRAFTS: list[dict] = []
_counter: dict[str, int] = defaultdict(int)

DRAFT_NOTE = "Seed draft; a human must check the gold answer against the source and add snippets."


def _source(s) -> dict:
    if isinstance(s, tuple):
        url, title = s
        return {"url": url, "title": title, "snippet": ""}
    if s.startswith("w:"):
        title = s[2:]
        return {"url": "https://en.wikipedia.org/wiki/" + quote(title.replace(" ", "_"), safe="(),'_-"),
                "title": f"{title} - Wikipedia", "snippet": ""}
    raise ValueError(f"unknown source spec {s!r}")


def g(cat, en, hi, hl, gold, variants, answer_type, sources, *, d="medium", ts=False, sd=None, notes="",
      is_trap=False, trap_type=None):
    _counter[cat] += 1
    DRAFTS.append({
        "id": f"{cat}-{_counter[cat]:03d}",
        "category": cat,
        "questions": {"en": en, "hi": hi, "hinglish": hl},
        "gold_answer": gold,
        "accepted_variants": list(variants),
        "answer_type": answer_type,
        "sources": [_source(s) for s in sources],
        "difficulty": d,
        "time_sensitive": ts,
        "is_trap": is_trap,
        "trap_type": trap_type,
        "sensitive_domain": sd,
        "status": "draft",
        "notes": " ".join(x for x in (DRAFT_NOTE, notes) if x),
    })


def trap(cat, en, hi, hl, gold, trap_type, sources, *, d="medium", sd=None, notes=""):
    g(cat, en, hi, hl, gold, [], "no_valid_answer", sources, d=d, sd=sd, notes=notes,
      is_trap=True, trap_type=trap_type)
