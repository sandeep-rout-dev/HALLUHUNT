import json

from conftest import make_group
from halluhunt.dataset.schema import Category
from halluhunt.dataset.store import delete_group, load_groups, next_id, save_group


def test_round_trip_and_sorted(tmp_path, group):
    second = make_group(id="geography-002", gold_answer="Goa")
    save_group(second, tmp_path)
    save_group(group, tmp_path)
    lines = (tmp_path / "groups" / "geography.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(l)["id"] for l in lines] == ["geography-001", "geography-002"]
    assert "क्षेत्रफल" in lines[0]  # stored as readable UTF-8, not \u escapes
    groups, errors = load_groups(tmp_path)
    assert errors == [] and [g.id for g in groups] == ["geography-001", "geography-002"]


def test_save_replaces_existing(tmp_path, group):
    save_group(group, tmp_path)
    save_group(make_group(gold_answer="Rajasthan (342,239 km²)"), tmp_path)
    groups, _ = load_groups(tmp_path)
    assert len(groups) == 1 and groups[0].gold_answer.startswith("Rajasthan (")


def test_bad_lines_reported_not_raised(tmp_path, group):
    save_group(group, tmp_path)
    path = tmp_path / "groups" / "geography.jsonl"
    path.write_text(path.read_text(encoding="utf-8") + "{not json\n" + '{"id": "x"}\n', encoding="utf-8")
    groups, errors = load_groups(tmp_path)
    assert len(groups) == 1
    assert [e.line for e in errors] == [2, 3]


def test_wrong_file_reported(tmp_path, group):
    (tmp_path / "groups").mkdir()
    (tmp_path / "groups" / "history.jsonl").write_text(group.model_dump_json() + "\n", encoding="utf-8")
    groups, errors = load_groups(tmp_path)
    assert groups == [] and "geography.jsonl" in errors[0].message


def test_delete_and_next_id(tmp_path, group):
    save_group(group, tmp_path)
    assert next_id(Category.GEOGRAPHY, [group]) == "geography-002"
    assert next_id(Category.HISTORY, [group]) == "history-001"
    assert delete_group(group.id, Category.GEOGRAPHY, tmp_path)
    assert not delete_group(group.id, Category.GEOGRAPHY, tmp_path)
