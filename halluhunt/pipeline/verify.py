"""Verification: is a claim Supported, Contradicted, or is there Not enough evidence?

For each claim:
1. Take the top evidence passages whole (about 3 sentences). Cutting them
   into single sentences scored worse: "It was commissioned ..." loses its
   subject and gets read as contradicting unrelated claims.
2. A multilingual NLI model scores every (passage, claim) pair:
   P(entailment), P(neutral), P(contradiction). For Hinglish claims both the
   original and the Devanagari version are scored, and the more decisive one
   is kept.
3. Number check: if the claim has numbers or years and the best evidence
   window has *different* ones on the same subject, that is a strong
   contradiction signal. NLI models are known to be weak at this.
4. Decision rule (placeholder thresholds, calibrated in step 2f):
   Supported if max entailment >= 0.6 and beats max contradiction;
   Contradicted if max contradiction >= 0.6, or the numbers disagree while
   entailment is low; otherwise Not enough evidence. If support and
   contradiction are both strong and nearly equal, only the article about the
   claim's subject counts; if that disagrees too, Not enough evidence.

The verdict always carries the evidence window it was based on, so it can be
shown and explained.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from functools import lru_cache

from .retrieve import Passage

NLI_MODEL = "MoritzLaurer/mDeBERTa-v3-base-mnli-xnli"
SUPPORTED, CONTRADICTED, NEI = "supported", "contradicted", "not_enough_evidence"

ENTAIL_T = 0.6
CONTRA_T = 0.6

_NUM = re.compile(r"\d+(?:[.,]\d+)*")


@dataclass
class Evidence:
    text: str
    title: str
    url: str
    lang: str
    entail: float
    neutral: float
    contra: float

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Verdict:
    label: str
    entail: float
    contra: float
    numbers_clash: bool
    evidence: Evidence | None
    reason: str
    all_scores: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["evidence"] = self.evidence.to_dict() if self.evidence else None
        return d


# --------------------------------------------------------------------- model

@lru_cache(maxsize=1)
def _nli():
    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    tok = AutoTokenizer.from_pretrained(NLI_MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(NLI_MODEL).eval()
    order = [model.config.id2label[i].lower() for i in range(3)]
    return tok, model, order, torch


def nli_scores(pairs: list[tuple[str, str]], batch_size: int = 16) -> list[dict[str, float]]:
    """[(premise, hypothesis)] -> [{'entailment': p, 'neutral': p, 'contradiction': p}]."""
    if not pairs:
        return []
    tok, model, order, torch = _nli()
    out: list[dict[str, float]] = []
    for i in range(0, len(pairs), batch_size):
        batch = pairs[i : i + batch_size]
        enc = tok([p for p, _ in batch], [h for _, h in batch], return_tensors="pt", padding=True,
                  truncation="only_first", max_length=320)
        with torch.inference_mode():
            probs = model(**enc).logits.softmax(-1).tolist()
        out += [dict(zip(order, row)) for row in probs]
    return out


# ------------------------------------------------------------------ helpers

def numbers(text: str) -> set[str]:
    return {n.replace(",", "") for n in _NUM.findall(text)}


def _is_year(n: str) -> bool:
    return n.isdigit() and len(n) == 4 and 1000 <= int(n) <= 2100


def numbers_clash(claim: str, evidence: str) -> bool:
    """True when the claim and evidence state numbers of the same kind and none of the claim's appear.

    Years are compared with years, other numbers with other numbers: "400 rooms" vs "commissioned in 1631"
    is not a clash. A window with no numbers is not a clash either (missing is not the same as different)."""
    c, e = numbers(claim), numbers(evidence)
    for kind in (_is_year, lambda n: not _is_year(n)):
        ck, ek = {n for n in c if kind(n)}, {n for n in e if kind(n)}
        if ck and ek and not (ck & ek):
            return True
    return False


CONFLICT_MARGIN = 0.15  # support and contradiction both strong and this close: the evidence disagrees
RELATED_T = 0.4  # entail + contra: below this the NLI model sees the window as unrelated (neutral)


# ------------------------------------------------------------------- verify

def verify(claim: str, evidence: list[Passage], claim_devanagari: str | None = None, *,
           scorer=nli_scores, entail_t: float = ENTAIL_T, contra_t: float = CONTRA_T) -> Verdict:
    hyps = [claim] + ([claim_devanagari] if claim_devanagari and claim_devanagari != claim else [])
    units = [(p.text, p) for p in evidence if p.text.strip()]
    if not units:
        return Verdict(NEI, 0.0, 0.0, False, None, "no evidence found")

    pairs = [(w, h) for w, _ in units for h in hyps]
    scores = scorer(pairs)
    best: list[tuple[dict, str, Passage]] = []
    for k, (w, p) in enumerate(units):
        group = scores[k * len(hyps) : (k + 1) * len(hyps)]
        # For each window, keep the hypothesis version the model is most decisive about.
        s = max(group, key=lambda d: max(d["entailment"], d["contradiction"]))
        best.append((s, w, p))

    def strongest(items):
        te = max(items, key=lambda x: x[0]["entailment"])
        tc = max(items, key=lambda x: x[0]["contradiction"])
        return te, tc, te[0]["entailment"], tc[0]["contradiction"]

    def conflicting(e_: float, c_: float) -> bool:
        return e_ >= entail_t and c_ >= contra_t and abs(e_ - c_) < CONFLICT_MARGIN

    scored = best
    top_e, top_c, e, c = strongest(best)
    if conflicting(e, c):
        # Trust the article about the claim's subject over passing mentions on other pages.
        own = [b for b in best if b[2].about_subject]
        if own:
            best = own
            top_e, top_c, e, c = strongest(best)
    # Number clash is judged on the window most related to the claim (highest entailment + contradiction).
    focus = max(best, key=lambda x: x[0]["entailment"] + x[0]["contradiction"])
    related = focus[0]["entailment"] + focus[0]["contradiction"] >= RELATED_T
    clash = related and numbers_clash(claim, focus[1])

    def ev(item) -> Evidence:
        s, w, p = item
        return Evidence(w, p.title, p.url, p.lang, round(s["entailment"], 4), round(s["neutral"], 4),
                        round(s["contradiction"], 4))

    if conflicting(e, c):
        label, item, reason = NEI, focus, f"the evidence disagrees (supports {e:.2f}, contradicts {c:.2f})"
    elif e >= entail_t and e > c and not clash:
        label, item, reason = SUPPORTED, top_e, f"evidence entails the claim (p={e:.2f})"
    elif c >= contra_t:
        label, item, reason = CONTRADICTED, top_c, f"evidence contradicts the claim (p={c:.2f})"
    elif clash and e < entail_t:
        label, item, reason = CONTRADICTED, focus, (
            f"numbers differ: claim says {', '.join(sorted(numbers(claim)))}, "
            f"evidence says {', '.join(sorted(numbers(focus[1])))}")
    else:
        label, item, reason = NEI, focus, f"no window clearly supports or contradicts (entail {e:.2f}, contra {c:.2f})"

    return Verdict(label, round(e, 4), round(c, 4), clash, ev(item), reason,
                   [{"window": w[:160], "title": p.title, **{k: round(v, 3) for k, v in s.items()}} for s, w, p in scored])
