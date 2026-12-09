import pytest
from fastapi.testclient import TestClient

from conftest import make_group
from halluhunt.annotate.app import create_app
from halluhunt.dataset.agreement import save_sample
from halluhunt.dataset.store import save_group


@pytest.fixture
def client(tmp_path, group):
    save_group(group, tmp_path)
    return TestClient(create_app(tmp_path)), tmp_path


def test_index_and_meta(client):
    c, _ = client
    assert "HalluHunt" in c.get("/").text
    meta = c.get("/api/meta").json()
    assert "hinglish" in meta["langs"] and meta["snippet_max"] == 300


def test_list_filter_and_get(client):
    c, _ = client
    assert len(c.get("/api/groups").json()) == 1
    assert c.get("/api/groups?category=history").json() == []
    assert len(c.get("/api/groups?q=rajasthan").json()) == 1
    assert c.get("/api/groups/geography-001").json()["gold_answer"] == "Rajasthan"
    assert c.get("/api/groups/geography-999").status_code == 404


def test_create_conflict_and_validation(client, group):
    c, _ = client
    body = group.model_dump(mode="json")
    assert c.post("/api/groups", json=body).status_code == 409
    body["id"] = c.get("/api/next-id?category=geography").json()["id"]
    assert body["id"] == "geography-002"
    assert c.post("/api/groups", json=body).status_code == 201
    bad = {**body, "id": "geography-003", "questions": {"en": "x?", "hi": "no devanagari", "hinglish": "x?"}}
    r = c.post("/api/groups", json=bad)
    assert r.status_code == 422 and "Devanagari" in r.json()["detail"][0]["message"]


def test_update_and_verify(client, group):
    c, _ = client
    body = group.model_dump(mode="json")
    body["notes"] = "checked area figure"
    assert c.put("/api/groups/geography-001", json=body).json()["notes"] == "checked area figure"
    # No snippet yet -> verify refused.
    assert c.post("/api/groups/geography-001/verify", json={"annotator": "Asha"}).status_code == 422
    body["sources"][0]["snippet"] = "Rajasthan is the largest state by area."
    c.put("/api/groups/geography-001", json=body)
    r = c.post("/api/groups/geography-001/verify", json={"annotator": "Asha"})
    assert r.status_code == 200 and r.json()["status"] == "verified" and r.json()["verified_by"] == ["Asha"]


def test_checks_endpoint(client):
    c, _ = client
    codes = {i["code"] for i in c.get("/api/checks").json()}
    assert "summary" in codes


def test_review_is_blind_and_agreement(client):
    c, data = client
    save_group(make_group(id="geography-002", questions={
        "en": "Smallest state by area?", "hi": "क्षेत्रफल में सबसे छोटा राज्य?", "hinglish": "Area mein sabse chhota state?"},
        gold_answer="Goa"), data)
    save_sample(data, ["geography-001", "geography-002"])
    label = {"gold_correct": "yes", "translations_equivalent": "yes", "category": "geography", "time_sensitive": False}
    assert c.put("/api/review/asha/geography-001", json=label).status_code == 200
    assert c.put("/api/review/ravi/geography-001", json={**label, "gold_correct": "no"}).status_code == 200
    queue = c.get("/api/review/asha").json()
    assert queue["done"] == 1 and queue["items"][0]["label"]["gold_correct"] == "yes"  # never Ravi's "no"
    assert c.put("/api/review/asha/geography-999", json=label).status_code == 400
    rep = c.get("/api/agreement?a=asha&b=ravi").json()
    assert rep["items"] == 1 and rep["fields"]["gold_correct"]["disagreements"] == ["geography-001"]
