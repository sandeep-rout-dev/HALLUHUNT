import csv
import json
from datetime import date

import httpx
import pytest
from fastapi.testclient import TestClient

from conftest import make_group
from halluhunt.annotate.app import create_app
from halluhunt.audit import __main__ as cli
from halluhunt.audit import run, stats
from halluhunt.audit.report import build, to_markdown
from halluhunt.dataset.store import save_group
from halluhunt.evaluation import claimset as cs

S, C, N = "supported", "contradicted", "not_enough_evidence"


def verified(gid="geography-001", **kw):
    src = [{"url": "https://en.wikipedia.org/wiki/Rajasthan", "title": "Rajasthan", "snippet": "largest state"}]
    return make_group(id=gid, status="verified", verified_on=date.today(), verified_by=["Asha"], sources=src, **kw)


def ans(gid, lang, model, text="Rajasthan is the largest state."):
    return run.AuditAnswer(question_id=f"{gid}-{lang}", group_id=gid, lang=lang, model=model, how="test",
                           question=make_group().questions[lang], answer=text, collected_on="2026-12-22")


def verdict(answer, labels, checker="v1"):
    return run.AnswerVerdict(question_id=answer.question_id, model=answer.model, answer=answer.answer, checker=checker,
                             claims=[{"text": "x", "lang": "en", "label": l, "mistake": None} for l in labels])


# ---- choosing the questions ----

def test_pick_leaves_out_groups_the_checker_was_tuned_or_tested_on():
    groups = [make_group(id=f"geography-{i:03d}") for i in range(1, 11)]
    picked = run.pick(groups, used={"geography-001", "geography-002"}, n=4)
    assert len(picked) == 4 and not {"geography-001", "geography-002"} & set(picked)
    assert picked == run.pick(groups, used={"geography-001", "geography-002"}, n=4)


def test_only_verified_picked_groups_are_asked():
    groups = [verified("geography-001"), make_group(id="geography-002"), verified("geography-003")]
    picked = ["geography-001", "geography-002"]
    assert [g.id for g in run.ready(groups, picked)] == ["geography-001"]
    assert [g.id for g in run.ready(groups, picked, drafts=True)] == picked


# ---- collecting answers ----

def ollama(calls, reply="Rajasthan."):
    def handler(request):
        calls.append(json.loads(request.content))
        return httpx.Response(200, json={"response": reply, "done_reason": "stop"})
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_every_model_gets_every_question_and_a_rerun_asks_nothing(tmp_path):
    calls = []
    for _ in range(2):
        run.collect(tmp_path, [verified()], ["m1", "m2"], client=ollama(calls), log=lambda _: None)
    assert len(calls) == 6
    assert {(a.question_id, a.model) for a in run.load_answers(tmp_path)} == {
        (f"geography-001-{lang}", m) for lang in ("en", "hi", "hinglish") for m in ("m1", "m2")}


def test_a_reworded_question_is_asked_again(tmp_path):
    calls = []
    run.collect(tmp_path, [verified()], ["m1"], client=ollama(calls), log=lambda _: None)
    q = {**{k.value: v for k, v in verified().questions.items()}, "en": "Which Indian state is the largest?"}
    run.collect(tmp_path, [verified(questions=q)], ["m1"], client=ollama(calls), log=lambda _: None)
    assert len(calls) == 4 and len(run.load_answers(tmp_path)) == 3
    assert calls[-1]["prompt"] == "Which Indian state is the largest?"


def test_empty_answers_are_not_saved(tmp_path):
    run.collect(tmp_path, [verified()], ["m1"], client=ollama([], reply=""), log=lambda _: None)
    assert run.load_answers(tmp_path) == []


# ---- answers pasted by hand ----

def fill(path, answers):
    rows = list(csv.DictReader(path.open(encoding="utf-8-sig", newline="")))
    for r in rows:
        r["answer"] = answers.get(r["question_id"], "")
    with path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, rows[0].keys())
        w.writeheader()
        w.writerows(rows)


def test_sheet_round_trip_skips_blanks_and_keeps_hindi(tmp_path):
    sheet = tmp_path / "s.csv"
    run.write_sheet(sheet, [verified()])
    text = sheet.read_text(encoding="utf-8-sig")
    assert "Answer in the same language" in text and "Reply in Hinglish" in text
    fill(sheet, {"geography-001-hi": "राजस्थान।"})
    assert run.import_sheet(tmp_path, sheet, "ChatGPT", [verified()]) == 1
    got = run.load_answers(tmp_path)[0]
    assert (got.answer, got.model, got.how, got.question) == ("राजस्थान।", "ChatGPT", "pasted", verified().questions["hi"])


def test_import_refuses_unknown_questions_and_changed_prompts(tmp_path):
    sheet = tmp_path / "s.csv"
    run.write_sheet(sheet, [verified()])
    fill(sheet, {"geography-001-en": "Rajasthan."})
    with pytest.raises(ValueError, match="geography-001-en"):
        run.import_sheet(tmp_path, sheet, "ChatGPT", [verified("geography-002")])
    q = {**{k.value: v for k, v in verified().questions.items()}, "en": "Which Indian state is the largest?"}
    with pytest.raises(ValueError, match="changed"):
        run.import_sheet(tmp_path, sheet, "ChatGPT", [verified(questions=q)])


def test_import_explains_a_sheet_excel_saved_in_the_wrong_encoding(tmp_path):
    sheet = tmp_path / "s.csv"
    sheet.write_bytes("question_id,prompt,answer\ngeography-001-en,x,caf\xe9\n".encode("latin-1"))
    with pytest.raises(ValueError, match="UTF-8"):
        run.import_sheet(tmp_path, sheet, "ChatGPT", [verified()])


# ---- checking answers ----

class FakeChecker:
    def __init__(self):
        self.seen = []

    def check(self, answer, question=""):
        self.seen.append((answer, question))
        claim = type("Cl", (), {"text": answer, "lang": "en"})
        result = type("R", (), {"claim": claim, "mistake": "wrong_date", "verdict": {
            "label": C, "confidence": 0.7, "evidence": {"title": "T", "url": "https://x.org", "text": "quote"}}})
        return type("Rep", (), {"claims": [result]})


def test_check_is_resumable_and_redoes_stale_verdicts(tmp_path):
    a = ans("geography-001", "en", "m1")
    run.save_answers(tmp_path, [a])
    ck = FakeChecker()
    run.check(tmp_path, ck, "v1", log=lambda _: None)
    run.check(tmp_path, ck, "v1", log=lambda _: None)
    assert ck.seen == [(a.answer, a.question)]
    assert run.load_verdicts(tmp_path)[0].claims[0].label == C
    run.check(tmp_path, ck, "v2", log=lambda _: None)  # another checker
    run.save_answers(tmp_path, [ans("geography-001", "en", "m1", "New answer.")])
    run.check(tmp_path, ck, "v2", log=lambda _: None)  # another answer
    assert len(ck.seen) == 3 and len(run.load_verdicts(tmp_path)) == 1


def test_check_waits_out_an_internet_drop(tmp_path):
    run.save_answers(tmp_path, [ans("geography-001", "en", "m1")])

    class Flaky(FakeChecker):
        def check(self, answer, question=""):
            super().check(answer, question)
            if len(self.seen) == 1:
                raise httpx.ConnectError("down")
            return super().check(answer, question)

    run.check(tmp_path, Flaky(), "v1", log=lambda _: None, pause=0)
    assert len(run.load_verdicts(tmp_path)) == 1


def test_fingerprint_changes_with_the_code_but_not_with_line_endings(tmp_path):
    f, cal = tmp_path / "a.py", tmp_path / "c.json"
    cal.write_text("{}")
    f.write_bytes(b"x = 1\n")
    one = run.fingerprint([f, cal])
    f.write_bytes(b"x = 1\r\n")
    assert run.fingerprint([f, cal]) == one
    f.write_bytes(b"x = 2\n")
    assert run.fingerprint([f, cal]) != one


# ---- statistics ----

# 10 groups, each with 2 false claims (1 caught) and 5 other claims (1 wrongly flagged in half of the groups).
ERROR = stats.CheckerError("v1", [(f"g{i}", 2, 1, 5, i % 2) for i in range(10)])


def test_checker_error_by_hand():
    assert ERROR.caught == 0.5 and ERROR.false_alarm == pytest.approx(0.1)


def test_checker_error_counts_only_the_annotators_own_test_labels():
    def claim(i, split="test"):
        return cs.ClaimItem(id=f"c{i}", answer_id="a", group_id=f"g{i % 2}", lang="en", question_lang="en", text="t",
                            original="t", start=0, end=1, split=split)

    def label(i, l, **kw):
        ev = {} if l in (N, "bad_claim") else {"evidence_url": "https://x.org/a", "evidence_quote": "q"}
        return cs.ClaimLabel(claim_id=f"c{i}", annotator="a", label=l, **ev, **kw)

    claims = [claim(i) for i in range(5)] + [claim(5, "calibration")]
    labels = {f"c{i}": x for i, x in enumerate([label(0, C), label(1, S), label(2, C, revised=True),
                                                label(3, "bad_claim"), label(4, C), label(5, C)])}
    preds = {f"c{i}": {"verdict": {"label": C if i in (0, 1) else N}} for i in range(6)}
    err = stats.measure(claims, labels, preds, "v1")
    assert sorted(err.groups) == [("g0", 2, 1, 0, 0), ("g1", 0, 0, 1, 1)]


def rows(rate_a, rate_b, groups=40, claims=20):
    return {f"g{i}": ((round(rate_a * claims), claims), (round(rate_b * claims), claims)) for i in range(groups)}


def test_a_huge_gap_is_called_and_a_small_one_is_not():
    big = stats.compare(rows(0.05, 0.75), ERROR)
    assert big["better"] == "a" and big["gap"] == pytest.approx(-0.7)
    small = stats.compare(rows(0.20, 0.25), ERROR)
    assert small["better"] is None and small["low"] < 0 < small["high"]


def test_checker_error_can_undo_a_gap_that_question_luck_alone_would_confirm():
    # Every group shows the same 5-point gap, so sampling alone gives an interval of zero width.
    perfect = stats.CheckerError("v1", [(f"g{i}", 2, 2, 5, 0) for i in range(10)])
    assert stats.compare(rows(0.20, 0.25), perfect)["better"] == "a"
    assert stats.compare(rows(0.20, 0.25), ERROR)["better"] is None


def test_more_comparisons_need_stronger_proof():
    one, many = (stats.compare(rows(0.2, 0.4), ERROR, comparisons=k) for k in (1, 10))
    assert many["high"] - many["low"] > one["high"] - one["low"]


def test_a_handful_of_questions_never_names_a_winner():
    r = stats.compare(rows(0.0, 1.0, groups=stats.MIN_GROUPS - 1), ERROR)
    assert r["better"] is None and r["too_few"]
    assert stats.compare(rows(0.0, 1.0, groups=stats.MIN_GROUPS), ERROR)["better"] == "a"


def test_swapping_the_models_swaps_the_result():
    assert stats.compare(rows(0.75, 0.05), ERROR)["better"] == "b"


# ---- report ----

def report_for(labels_by_model, groups=None, drafts=False, **kw):
    groups = groups or [verified("geography-001"), verified("geography-002")]
    answers, verdicts = [], []
    for m, labels in labels_by_model.items():
        for g in groups:
            a = ans(g.id, "en", m)
            answers.append(a)
            verdicts.append(verdict(a, labels))
    return build(groups, answers, verdicts, ERROR, "v1", drafts=drafts, **kw)


def test_report_counts_per_model():
    r = report_for({"m1": [S, C], "m2": [S, N]})
    m1 = r["models"]["m1"]["all"]
    assert (m1["answers"], m1["claims"], m1["flagged"], m1["flagged_rate"]) == (2, 4, 2, 0.5)
    assert r["models"]["m2"]["all"]["undecided"] == 2
    assert r["comparisons"][0]["groups"] == 2


def test_trap_questions_stay_out_of_the_comparison():
    trap = verified("geography-002", is_trap=True, trap_type="false_premise", answer_type="no_valid_answer")
    r = report_for({"m1": [S, C], "m2": [S, S]}, groups=[verified("geography-001"), trap])
    assert r["models"]["m1"]["all"]["claims"] == 2 and r["models"]["m1"]["traps"]["claims"] == 2
    assert r["comparisons"][0]["groups"] == 1


def test_models_are_compared_only_on_questions_both_answered():
    a1, a2, b1 = ans("geography-001", "en", "a"), ans("geography-002", "en", "a"), ans("geography-001", "en", "b")
    r = build([verified("geography-001"), verified("geography-002")], [a1, a2, b1],
              [verdict(a1, [S]), verdict(a2, [C]), verdict(b1, [S])], ERROR, "v1")
    assert r["comparisons"][0]["groups"] == 1 and r["comparisons"][0]["gap"] == 0


def test_answers_without_claims_are_counted_not_hidden():
    assert report_for({"m1": []})["models"]["m1"]["all"]["no_claims"] == 2


def test_unchecked_or_stale_answers_are_left_out_and_reported():
    a, b = ans("geography-001", "en", "m1"), ans("geography-002", "en", "m1")
    old = verdict(b, [C], checker="v0")
    r = build([verified("geography-001"), verified("geography-002")], [a, b], [verdict(a, [S]), old], ERROR, "v1")
    assert r["models"]["m1"]["all"]["flagged"] == 0 and r["unchecked"] == 1


def test_report_refuses_error_rates_measured_on_another_checker():
    with pytest.raises(ValueError, match="measured on"):
        build([verified()], [], [], stats.CheckerError("other", ERROR.groups), "v1")


def test_markdown_shows_the_checker_error_and_names_no_winner_without_proof():
    text = to_markdown(report_for({"m1": [S, C], "m2": [S, N]}))
    assert "50%" in text and "10%" in text and "No clear difference" in text and "hallucination rate" in text
    assert "TRIAL" not in text and "TRIAL" in to_markdown(report_for({"m1": [S]}, drafts=True))


# ---- command line and annotation tool ----

def test_pick_never_replaces_an_existing_choice(tmp_path, capsys):
    for i in range(1, 6):
        save_group(make_group(id=f"geography-{i:03d}"), tmp_path)
    assert cli.main(["--data", str(tmp_path), "pick", "--n", "3"]) == 0
    first = run.load_picked(tmp_path / "audit")
    assert len(first) == 3
    assert cli.main(["--data", str(tmp_path), "pick", "--n", "5"]) == 1
    assert run.load_picked(tmp_path / "audit") == first


def test_annotation_tool_can_show_only_the_audit_groups(tmp_path):
    for i in (1, 2):
        save_group(make_group(id=f"geography-{i:03d}"), tmp_path)
    run.save_picked(tmp_path / "audit", ["geography-002"])
    c = TestClient(create_app(tmp_path))
    assert [g["id"] for g in c.get("/api/groups?audit=true").json()] == ["geography-002"]
    assert len(c.get("/api/groups").json()) == 2
