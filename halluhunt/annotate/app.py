"""Internal annotation tool: add, check and verify question groups in a browser.

Run:  python -m halluhunt.annotate          (opens on http://127.0.0.1:8765)

It binds to localhost only. It is a private tool for building the dataset,
not part of the public site, so it has no login.
"""

from __future__ import annotations

import os
from datetime import date
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from pydantic import BaseModel, ValidationError

from halluhunt.audit.run import load_picked
from halluhunt.dataset import agreement
from halluhunt.dataset.checks import run_checks
from halluhunt.dataset.schema import (
    AnswerType, Category, Difficulty, Lang, QuestionGroup, SensitiveDomain, Status, TrapType, SNIPPET_MAX_CHARS,
)
from halluhunt.evaluation import claimset
from halluhunt.dataset.store import DEFAULT_DATA_DIR, delete_group, load_groups, next_id, save_group

STATIC = Path(__file__).parent / "static"


class VerifyRequest(BaseModel):
    annotator: str


def create_app(data_dir: Path | None = None) -> FastAPI:
    data = data_dir or Path(os.environ.get("HALLUHUNT_DATA", DEFAULT_DATA_DIR))
    app = FastAPI(title="HalluHunt annotation tool", docs_url="/api/docs")

    def all_groups() -> list[QuestionGroup]:
        groups, _ = load_groups(data)
        return groups

    def find(group_id: str) -> QuestionGroup:
        for g in all_groups():
            if g.id == group_id:
                return g
        raise HTTPException(404, f"no group {group_id}")

    def validate(payload: dict) -> QuestionGroup:
        try:
            return QuestionGroup.model_validate(payload)
        except ValidationError as exc:
            raise HTTPException(422, [
                {"field": ".".join(map(str, e["loc"])) or "group", "message": e["msg"]} for e in exc.errors()
            ]) from exc

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html")

    @app.get("/api/meta")
    def meta() -> dict:
        return {
            "categories": [c.value for c in Category],
            "langs": [l.value for l in Lang],
            "answer_types": [a.value for a in AnswerType],
            "statuses": [s.value for s in Status],
            "difficulties": [d.value for d in Difficulty],
            "trap_types": [t.value for t in TrapType],
            "sensitive_domains": [d.value for d in SensitiveDomain],
            "snippet_max": SNIPPET_MAX_CHARS,
            "today": date.today().isoformat(),
        }

    @app.get("/api/groups")
    def list_groups(category: str | None = None, status: str | None = None, q: str | None = None,
                    audit: bool = False) -> list[dict]:
        chosen = set(load_picked(data / "audit")) if audit else None
        out = []
        needle = (q or "").lower()
        for g in all_groups():
            if chosen is not None and g.id not in chosen:
                continue
            if category and g.category.value != category:
                continue
            if status and g.status.value != status:
                continue
            blob = " ".join([g.id, g.gold_answer, *g.questions.values()]).lower()
            if needle and needle not in blob:
                continue
            out.append({"id": g.id, "category": g.category.value, "status": g.status.value,
                        "is_trap": g.is_trap, "question": g.questions[Lang.EN]})
        return out

    @app.get("/api/load-errors")
    def load_errors() -> list[dict]:
        _, errors = load_groups(data)
        return [e.__dict__ for e in errors]

    @app.get("/api/groups/{group_id}")
    def get_group(group_id: str) -> dict:
        return find(group_id).model_dump(mode="json")

    @app.get("/api/next-id")
    def get_next_id(category: Category) -> dict:
        return {"id": next_id(category, all_groups())}

    @app.post("/api/groups", status_code=201)
    def create(payload: dict) -> dict:
        group = validate(payload)
        if any(g.id == group.id for g in all_groups()):
            raise HTTPException(409, f"{group.id} already exists")
        save_group(group, data)
        return group.model_dump(mode="json")

    @app.put("/api/groups/{group_id}")
    def update(group_id: str, payload: dict) -> dict:
        old = find(group_id)
        group = validate(payload)
        if group.id != group_id:
            raise HTTPException(400, "id in the URL and body differ")
        if group.category is not old.category:  # Moving category moves the line to another file.
            delete_group(old.id, old.category, data)
        save_group(group, data)
        return group.model_dump(mode="json")

    @app.post("/api/groups/{group_id}/verify")
    def verify(group_id: str, body: VerifyRequest) -> dict:
        """Mark verified today by this annotator. Fails if any source lacks a snippet."""
        name = body.annotator.strip()
        if not name:
            raise HTTPException(400, "annotator name required")
        g = find(group_id).model_dump(mode="json")
        g["status"] = Status.VERIFIED.value
        g["verified_on"] = date.today().isoformat()
        g["verified_by"] = sorted(set(g["verified_by"]) | {name})
        group = validate(g)
        save_group(group, data)
        return group.model_dump(mode="json")

    @app.get("/api/checks")
    def checks() -> list[dict]:
        return [i.to_dict() for i in run_checks(all_groups())]

    # ---- blind review for inter-annotator agreement ----

    @app.get("/api/review/{annotator}")
    def review_queue(annotator: str) -> dict:
        """Sample groups plus only *this* annotator's labels, so reviewers stay blind to each other."""
        try:
            mine = {l.group_id: l.model_dump(mode="json") for l in agreement.load_labels(data, annotator)}
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        ids = agreement.load_sample(data)
        by_id = {g.id: g for g in all_groups()}
        items = []
        for gid in ids:
            g = by_id.get(gid)
            if g is None:
                continue
            items.append({
                "id": g.id,
                "questions": {k.value: v for k, v in g.questions.items()},
                "gold_answer": g.gold_answer,
                "accepted_variants": g.accepted_variants,
                "sources": [s.model_dump() for s in g.sources],
                "label": mine.get(g.id),
            })
        return {"items": items, "done": sum(1 for i in items if i["label"])}

    @app.put("/api/review/{annotator}/{group_id}")
    def save_review(annotator: str, group_id: str, payload: dict) -> dict:
        if group_id not in agreement.load_sample(data):
            raise HTTPException(400, f"{group_id} is not in the agreement sample")
        try:
            label = agreement.ReviewLabel.model_validate({**payload, "group_id": group_id, "annotator": annotator})
            agreement.save_label(data, label)
        except (ValidationError, ValueError) as exc:
            raise HTTPException(422, str(exc)) from exc
        return label.model_dump(mode="json")

    @app.get("/api/agreement")
    def get_agreement(a: str = Query(...), b: str = Query(...)) -> dict:
        try:
            return agreement.agreement_report(agreement.load_labels(data, a), agreement.load_labels(data, b))
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc

    # ---- claim labelling for the checker's gold set ----

    @app.get("/api/claims/{annotator}")
    def claim_queue(annotator: str) -> dict:
        """Claims to label, with only this annotator's labels. The checker's verdict and the chatbot's name are
        left out on purpose: either could sway the label."""
        try:
            mine = claimset.load_labels(data, annotator)
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        answers = {a.id: a for a in claimset.load_answers(data)}
        sources = {g.id: [{"url": s.url, "title": s.title} for s in g.sources] for g in all_groups()}
        items = []
        for c in claimset.labelling_order(claimset.load_claims(data)):
            a = answers[c.answer_id]
            items.append({"id": c.id, "lang": c.lang, "question": a.question, "answer": a.answer, "start": c.start,
                          "end": c.end, "text": c.text, "sources": sources.get(c.group_id, []),
                          "test": c.split == "test",
                          "label": mine[c.id].model_dump() if c.id in mine else None})
        return {"items": items}

    @app.put("/api/claims/{annotator}/{claim_id}")
    def save_claim_label(annotator: str, claim_id: str, payload: dict) -> dict:
        if claim_id not in {c.id for c in claimset.load_claims(data)}:
            raise HTTPException(404, f"no claim {claim_id}")
        try:
            label = claimset.ClaimLabel.model_validate({**payload, "claim_id": claim_id, "annotator": annotator})
            claimset.save_label(data, label)
        except ValidationError as exc:
            raise HTTPException(422, [{"field": "label", "message": e["msg"].removeprefix("Value error, ")}
                                      for e in exc.errors()]) from exc
        except ValueError as exc:
            raise HTTPException(400, str(exc)) from exc
        return label.model_dump()

    return app


app = create_app()
