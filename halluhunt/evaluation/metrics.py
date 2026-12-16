"""Metrics: precision, recall and F1 per verdict, confidence intervals, and calibration error."""

from __future__ import annotations

import random
from collections import Counter

CLASSES = ("supported", "contradicted", "not_enough_evidence")


def prf(gold: list[str], pred: list[str]) -> dict:
    """Precision, recall, F1 per class, plus macro F1 (over classes that occur in gold) and accuracy."""
    if len(gold) != len(pred) or not gold:
        raise ValueError("need two equal-length, non-empty lists")
    out: dict = {"n": len(gold), "accuracy": sum(g == p for g, p in zip(gold, pred)) / len(gold), "classes": {}}
    for c in CLASSES:
        tp = sum(g == p == c for g, p in zip(gold, pred))
        n_pred, n_gold = pred.count(c), gold.count(c)
        p = tp / n_pred if n_pred else 0.0
        r = tp / n_gold if n_gold else 0.0
        out["classes"][c] = {"precision": p, "recall": r, "f1": 2 * p * r / (p + r) if p + r else 0.0, "support": n_gold}
    present = [c for c in CLASSES if c in gold]
    out["macro_f1"] = sum(out["classes"][c]["f1"] for c in present) / len(present)
    # The most harmful mistake: telling someone a false claim is true.
    false = [p for g, p in zip(gold, pred) if g == "contradicted"]
    out["false_called_supported"] = false.count("supported") / len(false) if false else None
    return out


def bootstrap_ci(gold: list[str], pred: list[str], groups: list[str], stat="macro_f1", n: int = 2000,
                 seed: int = 0) -> tuple[float, float]:
    """95% interval. Whole question groups are resampled, because claims from one answer are not independent."""
    by_group: dict[str, list[int]] = {}
    for i, g in enumerate(groups):
        by_group.setdefault(g, []).append(i)
    names, rng, vals = sorted(by_group), random.Random(seed), []
    for _ in range(n):
        idx = [i for g in rng.choices(names, k=len(names)) for i in by_group[g]]
        vals.append(prf([gold[i] for i in idx], [pred[i] for i in idx])[stat])
    vals.sort()
    return vals[int(0.025 * n)], vals[int(0.975 * n) - 1]


def reliability(conf: list[float], correct: list[bool], bins: int = 5) -> list[dict]:
    """Groups predictions by confidence. In a calibrated checker, "confidence" and "accuracy" match in every bin."""
    rows = []
    for b in range(bins):
        lo, hi = b / bins, (b + 1) / bins
        idx = [i for i, c in enumerate(conf) if lo <= c < hi or (b == bins - 1 and c == 1.0)]
        if idx:
            rows.append({"from": lo, "to": hi, "n": len(idx), "confidence": sum(conf[i] for i in idx) / len(idx),
                         "accuracy": sum(correct[i] for i in idx) / len(idx)})
    return rows


def ece(conf: list[float], correct: list[bool], bins: int = 5) -> float:
    """Expected calibration error: the average gap between confidence and accuracy, weighted by bin size."""
    return sum(r["n"] * abs(r["confidence"] - r["accuracy"]) for r in reliability(conf, correct, bins)) / len(conf)


def confusion(gold: list[str], pred: list[str]) -> dict[str, dict[str, int]]:
    c = Counter(zip(gold, pred))
    return {g: {p: c[(g, p)] for p in CLASSES} for g in CLASSES}
