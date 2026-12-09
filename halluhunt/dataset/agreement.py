"""Inter-annotator agreement: Cohen's kappa on a shared sample.

Two people label the same groups without seeing each other's answers. Raw
percent agreement overstates quality when one label dominates (if 95% of gold
answers are correct, two lazy annotators who always say "yes" agree 95%).
Kappa corrects for that:

    kappa = (p_observed - p_expected) / (1 - p_expected)

where p_expected is the agreement two annotators would reach by chance, given
how often each of them uses each label.
"""

from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from pydantic import BaseModel, ConfigDict

from .schema import Category, QuestionGroup


class ReviewLabel(BaseModel):
    """One annotator's independent judgement of one group."""

    model_config = ConfigDict(extra="forbid")

    group_id: str
    annotator: str
    gold_correct: str  # "yes" | "no" | "unsure": does the source support the gold answer?
    translations_equivalent: str  # "yes" | "no": do all three questions ask the same thing?
    category: Category
    time_sensitive: bool
    comment: str = ""


LABEL_FIELDS = ("gold_correct", "translations_equivalent", "category", "time_sensitive")


def cohen_kappa(a: list, b: list) -> float:
    if len(a) != len(b) or not a:
        raise ValueError("need two equal-length, non-empty label lists")
    n = len(a)
    p_o = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    p_e = sum(ca[k] * cb[k] for k in ca.keys() | cb.keys()) / (n * n)
    if p_e == 1.0:  # Both annotators used one identical label throughout.
        return 1.0
    return (p_o - p_e) / (1 - p_e)


def interpret(kappa: float) -> str:
    """Landis & Koch (1977) bands, the usual reference in papers."""
    for limit, word in [(0.0, "poor"), (0.2, "slight"), (0.4, "fair"), (0.6, "moderate"), (0.8, "substantial")]:
        if kappa <= limit:
            return word
    return "almost perfect"


def agreement_report(labels_a: list[ReviewLabel], labels_b: list[ReviewLabel]) -> dict:
    a = {l.group_id: l for l in labels_a}
    b = {l.group_id: l for l in labels_b}
    shared = sorted(a.keys() & b.keys())
    report: dict = {"items": len(shared), "fields": {}}
    if not shared:
        return report
    for field in LABEL_FIELDS:
        xa = [_value(getattr(a[g], field)) for g in shared]
        xb = [_value(getattr(b[g], field)) for g in shared]
        k = cohen_kappa(xa, xb)
        report["fields"][field] = {
            "kappa": round(k, 3),
            "percent_agreement": round(sum(x == y for x, y in zip(xa, xb)) / len(shared), 3),
            "band": interpret(k),
            "disagreements": [g for g, x, y in zip(shared, xa, xb) if x != y],
        }
    return report


def stratified_sample(groups: list[QuestionGroup], fraction: float = 0.2, seed: int = 42) -> list[str]:
    """Pick the same share from every category, so agreement isn't driven by one topic."""
    by_cat: dict[Category, list[str]] = defaultdict(list)
    for g in groups:
        by_cat[g.category].append(g.id)
    rng = random.Random(seed)
    picked: list[str] = []
    for cat in sorted(by_cat, key=lambda c: c.value):
        ids = sorted(by_cat[cat])
        k = max(1, round(len(ids) * fraction))
        picked += rng.sample(ids, min(k, len(ids)))
    return sorted(picked)


def annotations_dir(data_dir: Path) -> Path:
    return data_dir / "annotations"


def load_labels(data_dir: Path, annotator: str) -> list[ReviewLabel]:
    path = annotations_dir(data_dir) / f"{_safe(annotator)}.jsonl"
    if not path.exists():
        return []
    return [ReviewLabel.model_validate_json(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def save_label(data_dir: Path, label: ReviewLabel) -> None:
    path = annotations_dir(data_dir) / f"{_safe(label.annotator)}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = {l.group_id: l for l in load_labels(data_dir, label.annotator)}
    rows[label.group_id] = label
    path.write_text("".join(rows[k].model_dump_json() + "\n" for k in sorted(rows)), encoding="utf-8")


def load_sample(data_dir: Path) -> list[str]:
    path = annotations_dir(data_dir) / "sample.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def save_sample(data_dir: Path, ids: list[str]) -> None:
    path = annotations_dir(data_dir) / "sample.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(ids, indent=1) + "\n", encoding="utf-8")


def _value(v):
    return v.value if hasattr(v, "value") else v


def _safe(name: str) -> str:
    cleaned = "".join(ch for ch in name.strip().lower() if ch.isalnum() or ch in "-_")
    if not cleaned:
        raise ValueError("annotator name must contain letters or digits")
    return cleaned
