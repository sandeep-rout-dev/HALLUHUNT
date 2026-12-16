"""Turn raw model scores into a confidence that means something ("80% sure" is right 80% of the time).

A small multinomial logistic regression maps four features of a verdict to the probability of each class.
It is fitted on the calibration half only and stored as plain numbers in JSON, so the checker needs no
extra library to use it and anyone can read what it does.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

from .metrics import CLASSES

MIN_LABELS = 60  # below this a fitted confidence would mostly be noise
FEATURES = ("entail_logit", "contra_logit", "numbers_clash", "relevance")


def _logit(p: float) -> float:
    p = min(max(p, 0.001), 0.999)
    return math.log(p / (1 - p))


def features(verdict: dict) -> list[float]:
    return [_logit(verdict["entail"]), _logit(verdict["contra"]), float(verdict["numbers_clash"]),
            float(verdict.get("relevance") or 0.0)]


@dataclass
class Calibrator:
    weights: list[list[float]]  # one row per class
    bias: list[float]
    fitted_on: int

    def probabilities(self, verdict: dict) -> dict[str, float]:
        x = features(verdict)
        z = [b + sum(w * v for w, v in zip(row, x)) for row, b in zip(self.weights, self.bias)]
        top = max(z)
        e = [math.exp(v - top) for v in z]
        return dict(zip(CLASSES, (v / sum(e) for v in e)))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"classes": CLASSES, "features": FEATURES, **asdict(self)}, indent=1) + "\n",
                        encoding="utf-8", newline="\n")

    @classmethod
    def load(cls, path: Path) -> "Calibrator | None":
        if not path.exists():
            return None
        d = json.loads(path.read_text(encoding="utf-8"))
        return cls(d["weights"], d["bias"], d["fitted_on"])


def fit(verdicts: list[dict], gold: list[str], strength: float = 1.0) -> Calibrator:
    if len(gold) < MIN_LABELS:
        raise ValueError(f"need at least {MIN_LABELS} labelled calibration claims, have {len(gold)}")
    missing = [c for c in CLASSES if c not in gold]
    if missing:
        raise ValueError(f"no calibration examples of: {', '.join(missing)}")
    from sklearn.linear_model import LogisticRegression

    m = LogisticRegression(C=strength, max_iter=2000).fit([features(v) for v in verdicts], gold)
    order = [list(m.classes_).index(c) for c in CLASSES]
    return Calibrator([[float(w) for w in m.coef_[i]] for i in order], [float(m.intercept_[i]) for i in order], len(gold))
