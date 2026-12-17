"""The claim-level gold set: real chatbot answers, split into claims, labelled by people.

Files under data/claims/:
  answers.jsonl          one chatbot answer per line
  claims.jsonl           one claim per line, with its split ("calibration" or "test")
  labels/<name>.jsonl    one annotator's labels; machine annotators (MACHINE) may only be used for calibration

A claim's split is decided by its question group, so the same fact asked in another language can never be
in both halves. Otherwise the test half would partly measure memory.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Iterable, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from halluhunt.dataset.agreement import _safe
from halluhunt.dataset.schema import SNIPPET_MAX_CHARS

# Labels an AI chose or helped to choose: never evidence of accuracy. "first-batch" is mostly human work, but
# which labels are which was not recorded.
MACHINE = {"chatgpt", "assistant", "first-batch"}
LABELS = ("supported", "contradicted", "not_enough_evidence", "bad_claim")


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    id: str  # "<group>-<lang>"
    group_id: str
    lang: str
    question: str
    model: str
    answer: str
    collected_on: str


class ClaimItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str  # "<answer id>-c01"
    answer_id: str
    group_id: str
    lang: str  # language the claim is written in; chatbots often answer a Hinglish question in another one
    question_lang: str
    text: str  # with pronouns resolved: what the checker verifies
    original: str
    start: int
    end: int
    split: Literal["calibration", "test"]


class ClaimLabel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    claim_id: str
    annotator: str
    label: Literal["supported", "contradicted", "not_enough_evidence", "bad_claim"]
    evidence_url: str = ""
    evidence_quote: str = Field(default="", max_length=SNIPPET_MAX_CHARS)
    comment: str = ""
    # True when the annotator did not pick this verdict alone. Saving it again in the tool makes it theirs.
    revised: bool = False

    @model_validator(mode="after")
    def _needs_evidence(self) -> "ClaimLabel":
        if self.label in ("supported", "contradicted"):
            if not self.evidence_url.startswith(("http://", "https://")):
                raise ValueError("supported and contradicted labels need the link you used")
            if "wikipedia.org" in self.evidence_url and not re.match(
                    r"https?://[a-z\-]+(\.m)?\.wikipedia\.org/(wiki/.|w/index\.php\?.)", self.evidence_url):
                raise ValueError("this Wikipedia link is broken; copy it again from the address bar")
            if not self.evidence_quote.strip():
                raise ValueError("supported and contradicted labels need a short quote from the source")
        return self


def claims_dir(data_dir: Path) -> Path:
    return data_dir / "claims"


def _read(path: Path, model):
    if not path.exists():
        return []
    return [model.model_validate_json(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def _write(path: Path, rows: Iterable[BaseModel]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r.model_dump(mode="json"), ensure_ascii=False) + "\n" for r in rows),
                   encoding="utf-8", newline="\n")
    tmp.replace(path)


def load_answers(data_dir: Path) -> list[Answer]:
    return _read(claims_dir(data_dir) / "answers.jsonl", Answer)


def save_answers(data_dir: Path, rows: list[Answer]) -> None:
    _write(claims_dir(data_dir) / "answers.jsonl", sorted(rows, key=lambda r: r.id))


def load_claims(data_dir: Path) -> list[ClaimItem]:
    return _read(claims_dir(data_dir) / "claims.jsonl", ClaimItem)


def save_claims(data_dir: Path, rows: list[ClaimItem]) -> None:
    _write(claims_dir(data_dir) / "claims.jsonl", rows)


def _label_path(data_dir: Path, annotator: str) -> Path:
    return claims_dir(data_dir) / "labels" / f"{_safe(annotator)}.jsonl"


def load_labels(data_dir: Path, annotator: str) -> dict[str, ClaimLabel]:
    return {r.claim_id: r for r in _read(_label_path(data_dir, annotator), ClaimLabel)}


def own_labels(labels: dict[str, ClaimLabel]) -> dict[str, ClaimLabel]:
    """Only the verdicts the annotator decided alone: the main score uses nothing else."""
    return {k: v for k, v in labels.items() if not v.revised}


def save_label(data_dir: Path, label: ClaimLabel) -> None:
    rows = load_labels(data_dir, label.annotator)
    rows[label.claim_id] = label
    _write(_label_path(data_dir, label.annotator), [rows[k] for k in sorted(rows)])


def split_of(group_id: str) -> str:
    """Stable 50/50 split by question group."""
    return "test" if hashlib.sha256(group_id.encode()).digest()[0] % 2 else "calibration"


def labelling_order(claims: list[ClaimItem]) -> list[ClaimItem]:
    """The test half first: only people may label it, and it decides the accuracy numbers. Practice claims follow.

    Within a half, answers come in a fixed shuffled order, so whoever stops early has still covered every topic
    and language. Claims from one answer stay together, because they are easier to judge side by side."""
    return sorted(claims, key=lambda c: (c.split != "test", hashlib.sha256(c.answer_id.encode()).hexdigest(), c.start))


def build_claims(answers: list[Answer], find_subject=None) -> list[ClaimItem]:
    from halluhunt.pipeline.claims import extract_claims

    out = []
    for a in sorted(answers, key=lambda a: a.id):
        for i, c in enumerate(extract_claims(a.answer, find_subject=find_subject), 1):
            out.append(ClaimItem(id=f"{a.id}-c{i:02d}", answer_id=a.id, group_id=a.group_id, lang=c.lang,
                                 question_lang=a.lang, text=c.text,
                                 original=c.original, start=c.start, end=c.end, split=split_of(a.group_id)))
    return out
