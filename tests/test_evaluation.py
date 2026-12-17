import json
import math

import httpx
import pytest
from fastapi.testclient import TestClient

from conftest import make_group
from halluhunt.annotate.app import create_app
from halluhunt.dataset.store import save_group
from halluhunt.evaluation import claimset as cs
from halluhunt.evaluation.calibrate import Calibrator, fit
from halluhunt.evaluation.collect import ask, collect
from halluhunt.evaluation.metrics import bootstrap_ci, confusion, ece, prf, reliability

S, C, N = "supported", "contradicted", "not_enough_evidence"


def answer(**kw):
    return cs.Answer(**{"id": "geography-001-en", "group_id": "geography-001", "lang": "en", "question": "Largest state?",
                        "model": "qwen3:8b", "answer": "Rajasthan is the largest state of India. It has 33 districts.",
                        "collected_on": "2026-12-16", **kw})


def test_prf_by_hand():
    m = prf([S, S, C, N], [S, C, C, C])
    assert m["accuracy"] == 0.5
    assert m["classes"][S] == {"precision": 1.0, "recall": 0.5, "f1": pytest.approx(2 / 3), "support": 2}
    assert m["classes"][C]["precision"] == pytest.approx(1 / 3) and m["classes"][C]["recall"] == 1.0
    assert m["macro_f1"] == pytest.approx((2 / 3 + 0.5 + 0) / 3)
    assert m["false_called_supported"] == 0
    assert prf([C, C], [S, C])["false_called_supported"] == 0.5
    assert confusion([C, C], [S, C])[C] == {S: 1, C: 1, N: 0}


def test_ece_by_hand():
    assert ece([0.9, 0.9], [True, False]) == pytest.approx(0.4)  # 90% sure, right half the time
    assert ece([1.0, 1.0], [True, True]) == 0
    assert reliability([0.9, 0.3], [True, False])[0]["n"] == 1


def test_bootstrap_interval_contains_the_estimate_and_is_stable():
    gold, pred, groups = [S, C, S, C] * 5, [S, C, C, C] * 5, [f"g{i // 2}" for i in range(20)]
    lo, hi = bootstrap_ci(gold, pred, groups, n=300)
    assert lo <= prf(gold, pred)["macro_f1"] <= hi and (lo, hi) == bootstrap_ci(gold, pred, groups, n=300)


def v(e, c):
    return {"entail": e, "contra": c, "numbers_clash": False, "relevance": 0.9}


def test_calibrator_learns_saves_and_loads(tmp_path):
    cal = fit([v(0.95, 0.02)] * 30 + [v(0.02, 0.95)] * 30 + [v(0.1, 0.1)] * 30, [S] * 30 + [C] * 30 + [N] * 30)
    cal.save(tmp_path / "c.json")
    p = Calibrator.load(tmp_path / "c.json").probabilities(v(0.95, 0.02))
    assert max(p, key=p.get) == S and math.isclose(sum(p.values()), 1)
    assert Calibrator.load(tmp_path / "none.json") is None


def test_calibrator_refuses_too_little_data():
    with pytest.raises(ValueError, match="at least"):
        fit([v(0.9, 0)] * 5, [S] * 5)
    with pytest.raises(ValueError, match="no calibration examples"):
        fit([v(0.9, 0)] * 80, [S] * 80)


def test_claims_keep_spans_and_one_split_per_group():
    hi = answer(id="geography-001-hi", lang="hi", answer="राजस्थान भारत का सबसे बड़ा राज्य है।")
    claims = cs.build_claims([answer(), hi])
    assert len(claims) == 3 and len({c.split for c in claims}) == 1
    assert answer().answer[claims[0].start:claims[0].end] == claims[0].original
    splits = [cs.split_of(f"history-{i:03d}") for i in range(200)]
    assert 70 < splits.count("test") < 130


def test_labelling_order_puts_test_claims_first_and_keeps_answers_together():
    answers = [answer(id=f"history-{i:03d}-en", group_id=f"history-{i:03d}") for i in range(20)]
    order = cs.labelling_order(cs.build_claims(answers))
    splits = [c.split for c in order]
    assert splits == sorted(splits, reverse=True) and len(set(splits)) == 2
    ids = [c.answer_id for c in order if c.split == "test"]
    assert ids != sorted(ids) and all(order[i].answer_id == order[i + 1].answer_id for i in range(0, 40, 2))


def test_an_ai_s_labels_can_never_be_the_test_truth(tmp_path, capsys):
    from halluhunt.evaluation.__main__ import main
    assert main(["--data", str(tmp_path), "report", "ChatGPT"]) == 1
    assert "must be labelled by a person" in capsys.readouterr().out


def test_labels_need_evidence():
    with pytest.raises(ValueError, match="link"):
        cs.ClaimLabel(claim_id="x", annotator="a", label=S)
    with pytest.raises(ValueError, match="quote"):
        cs.ClaimLabel(claim_id="x", annotator="a", label=C, evidence_url="https://x.org")
    with pytest.raises(ValueError, match="broken"):
        cs.ClaimLabel(claim_id="x", annotator="a", label=S, evidence_quote="q", evidence_url="https://eTajn.wikipedia.org/wiki/")
    assert cs.ClaimLabel(claim_id="x", annotator="a", label=S, evidence_quote="q", evidence_url="https://hi.wikipedia.org/wiki/गोवा")
    assert cs.ClaimLabel(claim_id="x", annotator="a", label=N)


def test_collect_resumes_and_uses_one_model_per_group(tmp_path):
    for i in range(1, 5):
        save_group(make_group(id=f"geography-{i:03d}"), tmp_path)
    calls = []

    def handler(r):
        body = json.loads(r.content)
        calls.append(body["model"])
        return httpx.Response(200, json={"response": "<think>hmm</think> Rajasthan is the largest."})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert collect(tmp_path, ["a", "b"], 0.5, client, log=lambda m: None) == 6
    assert collect(tmp_path, ["a", "b"], 0.5, client, log=lambda m: None) == 6 and len(calls) == 6
    rows = cs.load_answers(tmp_path)
    assert rows[0].answer == "Rajasthan is the largest."
    per_group = {}
    for a in rows:
        per_group.setdefault(a.group_id, set()).add(a.model)
    assert all(len(m) == 1 for m in per_group.values()) and calls == ["a"] * 3 + ["b"] * 3


def test_label_tab_hides_the_model_and_other_annotators(tmp_path):
    save_group(make_group(), tmp_path)
    cs.save_answers(tmp_path, [answer()])
    cs.save_claims(tmp_path, cs.build_claims([answer()]))
    c = TestClient(create_app(tmp_path))
    items = c.get("/api/claims/asha").json()["items"]
    assert len(items) == 2 and "qwen" not in json.dumps(items) and items[0]["sources"]
    cid = items[0]["id"]
    bad = c.put(f"/api/claims/asha/{cid}", json={"label": S})
    assert bad.status_code == 422 and "link" in bad.json()["detail"][0]["message"]
    ok = {"label": S, "evidence_url": "https://en.wikipedia.org/wiki/Rajasthan", "evidence_quote": "Rajasthan is the largest"}
    assert c.put(f"/api/claims/asha/{cid}", json=ok).status_code == 200
    assert c.get("/api/claims/asha").json()["items"][0]["label"]["label"] == S
    assert c.get("/api/claims/ravi").json()["items"][0]["label"] is None
    assert c.put("/api/claims/asha/nope", json=ok).status_code == 404


def test_unfinished_thinking_and_cut_off_sentences_are_never_saved():
    def client(**reply):
        return httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(200, json=reply)))

    assert ask(client(response="<think>Okay, the user asks"), "m", "q") == ""
    assert ask(client(response="It opened in 1951. It is in We", done_reason="length"), "m", "q") == "It opened in 1951."
    assert ask(client(response="It opened in 1951"), "m", "q") == "It opened in 1951"


def test_long_runs_wait_for_the_internet_to_come_back():
    from halluhunt.evaluation.__main__ import through_outages
    tries = []

    def check():
        tries.append(1)
        if len(tries) < 4:
            raise httpx.ConnectError("down")
        return "done"

    assert through_outages(check, pause=0) == "done"
    with pytest.raises(httpx.ConnectError):
        through_outages(lambda: (_ for _ in ()).throw(httpx.ConnectError("down")), pause=0, give_up_after=3)


def test_revised_labels_stay_out_of_the_main_score_until_the_annotator_saves_them():
    from halluhunt.evaluation import claimset as cs

    mine = cs.ClaimLabel(claim_id="a", annotator="x", label="bad_claim")
    changed = cs.ClaimLabel(claim_id="b", annotator="x", label="bad_claim", revised=True)
    assert set(cs.own_labels({"a": mine, "b": changed})) == {"a"}
