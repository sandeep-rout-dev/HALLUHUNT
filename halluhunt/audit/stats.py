"""How wrong is the checker, and is a gap between two chatbots bigger than that?

The checker flags a claim as false. It catches only part of the false claims and also flags some claims that are
not false. Both rates were measured on hand-labelled claims, and both are uncertain because that test was small.
"""

from __future__ import annotations

import json
import random
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from halluhunt.evaluation.claimset import own_labels

FALSE = "contradicted"
DRAWS = 4000
MIN_GROUPS = 20  # with fewer, resampling the same few questions makes the interval look far too certain


@dataclass
class CheckerError:
    checker: str  # fingerprint of the checker that was measured
    groups: list[tuple[str, int, int, int, int]]  # group, false claims, caught, other claims, wrongly flagged

    @property
    def caught(self) -> float:
        return sum(g[2] for g in self.groups) / sum(g[1] for g in self.groups)

    @property
    def false_alarm(self) -> float:
        return sum(g[4] for g in self.groups) / sum(g[3] for g in self.groups)

    def draw(self, rng: random.Random) -> tuple[float, float]:
        """Both rates as another test of the same size might have found them."""
        while True:
            s = rng.choices(self.groups, k=len(self.groups))
            false, other = sum(g[1] for g in s), sum(g[3] for g in s)
            if false and other:
                return sum(g[2] for g in s) / false, sum(g[4] for g in s) / other

    def intervals(self) -> tuple[tuple[float, float], tuple[float, float]]:
        rng = random.Random(0)
        draws = [self.draw(rng) for _ in range(DRAWS)]
        return _interval([d[0] for d in draws], 0.05), _interval([d[1] for d in draws], 0.05)

    def save(self, path: Path) -> None:
        path.write_text(json.dumps({"checker": self.checker, "columns": ["group", "false", "caught", "other", "wrongly_flagged"],
                                    "groups": self.groups}, indent=1) + "\n", encoding="utf-8", newline="\n")

    @classmethod
    def load(cls, path: Path) -> "CheckerError":
        d = json.loads(path.read_text(encoding="utf-8"))
        return cls(d["checker"], [tuple(g) for g in d["groups"]])


def measure(claims, labels, preds: dict[str, dict], checker: str) -> CheckerError:
    """From the same labels as the published test score: the test half, verdicts the annotator chose alone."""
    n: Counter = Counter()
    own = own_labels(labels)
    for c in claims:
        if c.split != "test" or c.id not in own or c.id not in preds or own[c.id].label == "bad_claim":
            continue
        kind = "false" if own[c.id].label == FALSE else "other"
        n[c.group_id, kind] += 1
        n[c.group_id, kind, "flagged"] += preds[c.id]["verdict"]["label"] == FALSE
    return CheckerError(checker, [(g, n[g, "false"], n[g, "false", "flagged"], n[g, "other"], n[g, "other", "flagged"])
                                  for g in sorted({k[0] for k in n})])


def _interval(values: list[float], alpha: float) -> tuple[float, float]:
    values, n = sorted(values), len(values)
    cut = int(alpha / 2 * n)
    return values[cut], values[n - 1 - cut]


def rate_interval(counts: list[tuple[int, int]]) -> tuple[float, float]:
    """95% interval of a flagged rate over question groups. Checker error is not included."""
    counts = [c for c in counts if c[1]]
    rng, vals = random.Random(0), []
    for _ in range(DRAWS):
        s = rng.choices(counts, k=len(counts))
        vals.append(sum(f for f, _ in s) / sum(n for _, n in s))
    return _interval(vals, 0.05)


Pair = tuple[tuple[int, int], tuple[int, int]]


def compare(groups: dict[str, Pair], error: CheckerError, comparisons: int = 1) -> dict:
    """The gap in flagged rate (a minus b), with an interval that covers question luck and checker error.

    The checker may be better at judging one chatbot than the other, for example because it writes simpler
    sentences. So each draw gives the two chatbots separate checker error rates, within what the checker's test
    allows, and adds the gap those would create by themselves. With several comparisons each one gets a wider
    interval (Bonferroni), or some gap would look real by luck.
    """
    pairs = list(groups.values())

    def rates(sample: list[Pair]) -> tuple[float, float] | None:
        na, nb = sum(a[1] for a, _ in sample), sum(b[1] for _, b in sample)
        return (sum(a[0] for a, _ in sample) / na, sum(b[0] for _, b in sample) / nb) if na and nb else None

    seen = rates(pairs)
    if seen is None:
        return {"groups": len(pairs), "gap": None, "too_few": True, "low": None, "high": None, "better": None}
    gap = seen[0] - seen[1]
    too_few = sum(1 for a, b in pairs if a[1] or b[1]) < MIN_GROUPS
    out = {"groups": len(pairs), "gap": gap, "too_few": too_few}
    power = error.caught - error.false_alarm
    if power <= 0:  # it flags true claims as often as false ones, so its counts say nothing
        return out | {"low": -1.0, "high": 1.0, "better": None}
    # Roughly what share of claims is really false; decides which of the two error rates matters more.
    false_share = min(1.0, max(0.0, (sum(seen) / 2 - error.false_alarm) / power))
    rng, vals = random.Random(0), []
    while len(vals) < DRAWS:
        r = rates(rng.choices(pairs, k=len(pairs)))
        if r is None:
            continue
        (ca, fa), (cb, fb) = error.draw(rng), error.draw(rng)
        vals.append(r[0] - r[1] + false_share * (ca - cb) + (1 - false_share) * (fa - fb))
    low, high = _interval(vals, 0.05 / comparisons)
    return out | {"low": low, "high": high, "better": None if too_few else "a" if high < 0 else "b" if low > 0 else None}
