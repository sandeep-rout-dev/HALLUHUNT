"""The audit's data: which questions, what each chatbot answered, and what the checker said about it.

Files in the audit folder (data/audit, or build/audit_trial for a rehearsal on unverified drafts):
  groups.json      the question groups chosen for the audit, fixed before any answer is seen
  answers.jsonl    one line per question and chatbot
  verdicts.jsonl   one line per answer: its claims and the checker's verdict on each

Every step saves as it goes and skips finished work, so a stopped run continues where it was.
"""

from __future__ import annotations

import csv
import hashlib
import json
from datetime import date
from pathlib import Path

import httpx
from pydantic import BaseModel, ConfigDict

from halluhunt.dataset.agreement import stratified_sample
from halluhunt.dataset.schema import Lang, QuestionGroup, Status
from halluhunt.evaluation.__main__ import through_outages
from halluhunt.evaluation.claimset import _read, _write
from halluhunt.evaluation.collect import HINGLISH, OLLAMA, SYSTEM, ask

SEED = 2026


class AuditAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    question_id: str
    group_id: str
    lang: str  # the language of the question
    question: str
    model: str
    how: str  # "pasted", or "ollama" with the model's exact version
    answer: str
    collected_on: str


class CheckedClaim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    lang: str
    label: str
    mistake: str | None = None
    confidence: float | None = None
    evidence_title: str = ""
    evidence_url: str = ""


class AnswerVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    question_id: str
    model: str
    answer: str  # the text that was checked: if the answer changes, this verdict no longer counts
    checker: str
    claims: list[CheckedClaim]


# ---------------------------------------------------------------- questions

def pick(groups: list[QuestionGroup], used: set[str], n: int) -> list[str]:
    """About n groups, spread over all topics. Groups in `used` shaped or tested the checker, so they are left out."""
    fresh = [g for g in groups if g.id not in used and g.status is not Status.REJECTED]
    return stratified_sample(fresh, min(1.0, n / len(fresh)), SEED) if fresh else []


def save_picked(folder: Path, ids: list[str]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "groups.json").write_text(json.dumps(ids, indent=1) + "\n", encoding="utf-8", newline="\n")


def load_picked(folder: Path) -> list[str]:
    path = folder / "groups.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def ready(groups: list[QuestionGroup], picked: list[str], drafts: bool = False) -> list[QuestionGroup]:
    """The picked groups that may be asked: verified by a person, unless this is a rehearsal."""
    return [g for g in groups if g.id in picked and (drafts or g.status is Status.VERIFIED)]


# ------------------------------------------------------------------ answers

def load_answers(folder: Path) -> list[AuditAnswer]:
    return _read(folder / "answers.jsonl", AuditAnswer)


def save_answers(folder: Path, rows: list[AuditAnswer]) -> None:
    _write(folder / "answers.jsonl", sorted(rows, key=lambda r: (r.model, r.question_id)))


def instructions(lang: Lang) -> str:
    return SYSTEM + (HINGLISH if lang is Lang.HINGLISH else "")


def _answer(g: QuestionGroup, lang: Lang, model: str, how: str, text: str) -> AuditAnswer:
    return AuditAnswer(question_id=g.question_id(lang), group_id=g.id, lang=lang.value, question=g.questions[lang],
                       model=model, how=how, answer=text, collected_on=date.today().isoformat())


def local_versions(client: httpx.Client | None = None) -> dict[str, str]:
    """Installed Ollama models and their exact versions."""
    r = (client or httpx).get(f"{OLLAMA}/api/tags")
    r.raise_for_status()
    return {m["name"]: m["digest"][:12] for m in r.json()["models"]}


def collect(folder: Path, groups: list[QuestionGroup], models: list[str], client: httpx.Client | None = None,
            versions: dict[str, str] | None = None, log=print) -> None:
    """Ask every model every question. One model at a time: loading 5 GB models back and forth is slow."""
    client = client or httpx.Client(timeout=900)
    done = {(a.model, a.question_id): a for a in load_answers(folder)}
    todo = [(m, g, lang) for m in models for g in groups for lang in Lang
            if (old := done.get((m, g.question_id(lang)))) is None or old.question != g.questions[lang]]
    for i, (model, g, lang) in enumerate(todo, 1):
        text = ask(client, model, g.questions[lang], instructions(lang))
        if not text:
            log(f"{i}/{len(todo)} {g.question_id(lang)}: empty answer from {model}, skipped")
            continue
        how = f"ollama {(versions or {}).get(model, '')}".strip()
        done[model, g.question_id(lang)] = _answer(g, lang, model, how, text)
        save_answers(folder, list(done.values()))
        log(f"{i}/{len(todo)} {g.question_id(lang)} [{model}] {text[:80]}")


def _prompts(groups: list[QuestionGroup]) -> dict[str, tuple[QuestionGroup, Lang, str]]:
    return {g.question_id(lang): (g, lang, f"{instructions(lang)}\n\n{g.questions[lang]}")
            for g in groups for lang in Lang}


def write_sheet(path: Path, groups: list[QuestionGroup]) -> None:
    """A spreadsheet of prompts to paste into a chatbot's website, with a column for its answers."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8-sig", newline="") as fh:  # "x": never overwrite pasted answers
        w = csv.writer(fh)
        w.writerow(["question_id", "prompt", "answer"])
        w.writerows([qid, prompt, ""] for qid, (_, _, prompt) in _prompts(groups).items())


def import_sheet(folder: Path, path: Path, model: str, groups: list[QuestionGroup]) -> int:
    """Read a filled-in sheet. Nothing is saved unless every filled row is good."""
    try:
        with path.open(encoding="utf-8-sig", newline="") as fh:
            rows = [r for r in csv.DictReader(fh) if (r.get("answer") or "").strip()]
    except UnicodeDecodeError as exc:
        raise ValueError(f"{path.name} is not UTF-8, so Hindi would be damaged. In Excel, save it as "
                         "'CSV UTF-8 (Comma delimited)'") from exc
    known, new = _prompts(groups), {}
    for r in rows:
        qid = r.get("question_id")
        if qid not in known:
            raise ValueError(f"{qid} is not one of the audit's questions")
        g, lang, prompt = known[qid]
        if r["prompt"].split() != prompt.split():
            raise ValueError(f"the prompt of {qid} has changed since this sheet was made; make a new sheet")
        new[model, qid] = _answer(g, lang, model, "pasted", r["answer"].strip())
    if new:
        save_answers(folder, list(({(a.model, a.question_id): a for a in load_answers(folder)} | new).values()))
    return len(new)


# ----------------------------------------------------------------- verdicts

def fingerprint(files: list[Path] | None = None) -> str:
    """Identifies the checker by its code and fitted numbers, so results of two versions are never mixed."""
    if files is None:
        from halluhunt.pipeline import checker

        files = [*sorted(Path(checker.__file__).parent.glob("*.py")), checker.CALIBRATION]
    h = hashlib.sha256()
    for f in files:
        h.update(f.name.encode() + b"\0" + f.read_bytes().replace(b"\r\n", b"\n") + b"\0")
    return h.hexdigest()[:12]


def load_verdicts(folder: Path) -> list[AnswerVerdict]:
    return _read(folder / "verdicts.jsonl", AnswerVerdict)


def is_current(v: AnswerVerdict | None, a: AuditAnswer, checker: str) -> bool:
    return v is not None and v.answer == a.answer and v.checker == checker


def check(folder: Path, checker, version: str, log=print, pause: float = 30) -> None:
    done = {(v.model, v.question_id): v for v in load_verdicts(folder)}
    todo = [a for a in load_answers(folder) if not is_current(done.get((a.model, a.question_id)), a, version)]
    # Questions in turn, not models in turn: a run stopped early still has the same questions for every model.
    for i, a in enumerate(sorted(todo, key=lambda a: (a.question_id, a.model)), 1):
        report = through_outages(lambda: checker.check(a.answer, question=a.question), pause=pause)
        claims = []
        for c in report.claims:
            ev = c.verdict.get("evidence") or {}
            claims.append(CheckedClaim(text=c.claim.text, lang=c.claim.lang, label=c.verdict["label"], mistake=c.mistake,
                                       confidence=c.verdict.get("confidence"), evidence_title=ev.get("title", ""),
                                       evidence_url=ev.get("url", "")))
        done[a.model, a.question_id] = AnswerVerdict(question_id=a.question_id, model=a.model, answer=a.answer,
                                                     checker=version, claims=claims)
        _write(folder / "verdicts.jsonl", [done[k] for k in sorted(done)])
        log(f"{i}/{len(todo)} {a.question_id} [{a.model}] {[c.label for c in claims]}")
