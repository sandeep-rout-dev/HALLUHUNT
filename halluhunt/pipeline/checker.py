"""The whole checker: answer text in, one explained verdict per claim out.

    from halluhunt.pipeline.checker import Checker
    report = Checker().check("Taj Mahal Akbar ne 1653 mein banwaya tha.")

Each claim result has the claim (with its character span for highlighting),
its language, the verdict, the evidence with title and link, the type of
mistake, a "why" in the claim's language, and any references it cites.
Claims are verified one by one; `on_claim` lets a caller stream results as
they come (the website will show them claim by claim).
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Callable

from halluhunt.config import ROOT
from halluhunt.evaluation.calibrate import Calibrator

from .citations import MISMATCH, NOT_FOUND, Citation, Online, check_citations
from .claims import Claim, extract_claims, topic_of
from .explain import default_ranker, explain
from .lang import detect, detect_answer
from .retrieve import Retriever, mentions
from .taxonomy import classify
from .translit import Transliterator, default_transliterator
from .verify import CONTRADICTED, verify

CALIBRATION = ROOT / "data" / "models" / "calibration.json"


@dataclass
class ClaimResult:
    claim: Claim
    devanagari: str | None
    verdict: dict
    mistake: str | None
    explanation: dict
    citations: list[Citation]
    seconds: float

    def to_dict(self) -> dict:
        return {"claim": self.claim.to_dict(), "devanagari": self.devanagari, "verdict": self.verdict,
                "mistake": self.mistake, "explanation": self.explanation,
                "citations": [c.to_dict() for c in self.citations], "seconds": round(self.seconds, 2)}


@dataclass
class Report:
    answer: str
    lang: str
    claims: list[ClaimResult] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)  # every reference, also ones outside any claim

    @property
    def counts(self) -> dict[str, int]:
        out = {"supported": 0, "contradicted": 0, "not_enough_evidence": 0}
        for c in self.claims:
            out[c.verdict["label"]] += 1
        return out

    def to_dict(self) -> dict:
        return {"answer": self.answer, "lang": self.lang, "counts": self.counts,
                "claims": [c.to_dict() for c in self.claims], "citations": [c.to_dict() for c in self.citations]}


class Checker:
    def __init__(self, retriever: Retriever | None = None, transliterator: Transliterator | None = None,
                 top_k: int = 3, verifier=verify, online: Online | None = None, ranker=default_ranker,
                 calibrator: Calibrator | None = None):
        self.retriever = retriever or Retriever()
        self.transliterator = transliterator if transliterator is not None else default_transliterator()
        self.top_k = top_k
        self.verifier = verifier
        self.online = online or Online()
        self.ranker = ranker
        self.calibrator = calibrator or Calibrator.load(CALIBRATION)

    def check(self, answer: str, on_claim: Callable[[ClaimResult], None] | None = None, question: str = "") -> Report:
        """Check an answer. Passing the question it replied to helps find the right evidence."""
        report = Report(answer, detect_answer(answer), citations=check_citations(answer, self.online))
        claims = extract_claims(answer, find_subject=self.retriever.subject)
        hinglish = [c.text for c in claims if c.lang == "hinglish"]
        deva = dict(zip(hinglish, self.transliterator(hinglish))) if hinglish else {}
        context = self.retriever.context(question, answer) if claims else []
        for c in claims:
            t = time.time()
            cited = [x for x in report.citations if c.start <= x.start < c.end]
            d = deva.get(c.text)
            verdict, mistake, unknown = self._judge(c.text, d, cited, context)
            why = explain(c.text, c.lang, verdict, cited, unknown, self.ranker)
            result = ClaimResult(c, d, verdict, mistake, why, cited, time.time() - t)
            report.claims.append(result)
            if on_claim:
                on_claim(result)
        return report

    def check_claim(self, text: str, question: str = "", answer: str = "") -> tuple[dict, str | None]:
        """Verdict and mistake type for one ready-made claim (used by the evaluation)."""
        deva = self.transliterator([text])[0] if detect(text).lang == "hinglish" else None
        context = self.retriever.context(question, answer) if question or answer else []
        return self._judge(text, deva, check_citations(text, self.online), context)[:2]

    def _judge(self, text: str, deva: str | None, cited: list[Citation],
               context: list[tuple[str, str]]) -> tuple[dict, str | None, str | None]:
        evidence = self.retriever(text, devanagari=deva, top_k=self.top_k, context=context)
        unknown = self._unknown_name(text, evidence)
        # Pages that never name the thing can't tell us about it, so they are not used as evidence.
        verdict = self.verifier(text, [] if unknown else evidence, deva).to_dict()
        # How sure we are of this label. None until step 2f has fitted it on labelled claims: no made-up numbers.
        verdict["confidence"] = (round(self.calibrator.probabilities(verdict)[verdict["label"]], 3)
                                 if self.calibrator and verdict["evidence"] else None)
        self._apply_law(verdict, cited)
        passage = verdict["evidence"]["text"] if verdict["evidence"] else ""
        return verdict, classify(text, verdict["label"], passage, cited, unknown), unknown

    @staticmethod
    def _apply_law(verdict: dict, cited: list[Citation]) -> None:
        """A claim resting on a section that doesn't exist, or is about something else, is wrong whatever
        Wikipedia says nearby. Outdated sections only get a note: "IPC 302 punished murder" is still true."""
        wrong = [c for c in cited if c.kind == "law" and c.status in (NOT_FOUND, MISMATCH)]
        if wrong:
            verdict.update(label=CONTRADICTED, reason=wrong[0].detail, evidence=None, confidence=None)

    def _unknown_name(self, claim: str, evidence: list) -> str | None:
        """A multi-word name from the claim that appears in no evidence and nowhere on Wikipedia."""
        if any(p.about_subject for p in evidence):  # the claim's subject has its own article
            return None
        name = topic_of(claim)
        words = name.split() if name else []
        # Hinglish runs names together ("Hockey World Cup Odisha"), so any two neighbouring words count as a match.
        pairs = tuple(" ".join(words[i : i + 2]) for i in range(len(words) - 1))
        if not pairs or any(mentions(p.text, pairs) for p in evidence):
            return None
        return None if self.retriever.name_is_known(name) else name
