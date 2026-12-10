"""The whole checker: answer text in, one verdict per claim out.

    from halluhunt.pipeline.checker import Checker
    report = Checker().check("Taj Mahal Akbar ne 1653 mein banwaya tha.")

Each claim result has the claim (with its character span for highlighting),
its language, the verdict, the evidence window with title and link, and
timings. Claims are verified one by one; `on_claim` lets a caller stream
results as they come (the website will show them claim by claim).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

from .claims import Claim, extract_claims
from .lang import detect_answer
from .retrieve import Retriever
from .translit import Transliterator, default_transliterator
from .verify import verify


@dataclass
class ClaimResult:
    claim: Claim
    devanagari: str | None
    verdict: dict
    seconds: float

    def to_dict(self) -> dict:
        return {"claim": self.claim.to_dict(), "devanagari": self.devanagari, "verdict": self.verdict,
                "seconds": round(self.seconds, 2)}


@dataclass
class Report:
    answer: str
    lang: str
    claims: list[ClaimResult] = field(default_factory=list)

    @property
    def counts(self) -> dict[str, int]:
        out = {"supported": 0, "contradicted": 0, "not_enough_evidence": 0}
        for c in self.claims:
            out[c.verdict["label"]] += 1
        return out

    def to_dict(self) -> dict:
        return {"answer": self.answer, "lang": self.lang, "counts": self.counts,
                "claims": [c.to_dict() for c in self.claims]}


class Checker:
    def __init__(self, retriever: Retriever | None = None, transliterator: Transliterator | None = None,
                 top_k: int = 3, verifier=verify):
        self.retriever = retriever or Retriever()
        self.transliterator = transliterator if transliterator is not None else default_transliterator()
        self.top_k = top_k
        self.verifier = verifier

    def check(self, answer: str, on_claim: Callable[[ClaimResult], None] | None = None) -> Report:
        report = Report(answer, detect_answer(answer))
        claims = extract_claims(answer)
        hinglish = [c.text for c in claims if c.lang == "hinglish"]
        deva = dict(zip(hinglish, self.transliterator(hinglish))) if hinglish else {}
        for c in claims:
            t = time.time()
            d = deva.get(c.text)
            evidence = self.retriever(c.text, devanagari=d, top_k=self.top_k)
            verdict = self.verifier(c.text, evidence, d)
            result = ClaimResult(c, d, verdict.to_dict(), time.time() - t)
            report.claims.append(result)
            if on_claim:
                on_claim(result)
        return report
