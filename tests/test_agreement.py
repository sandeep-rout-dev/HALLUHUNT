import pytest

from conftest import make_group
from halluhunt.dataset.agreement import (
    ReviewLabel, agreement_report, cohen_kappa, interpret, load_labels, save_label, stratified_sample,
)


def test_kappa_known_values():
    assert cohen_kappa(["y", "n", "y", "n"], ["y", "n", "y", "n"]) == 1.0
    # p_o = 0.8, p_e = 0.5 -> kappa 0.6
    a = ["y"] * 5 + ["n"] * 5
    b = ["y", "y", "y", "y", "n", "n", "n", "n", "n", "y"]
    assert cohen_kappa(a, b) == pytest.approx(0.6)
    a2 = ["y"] * 7 + ["n"] * 3
    b2 = ["y"] * 5 + ["n"] * 2 + ["y"] * 2 + ["n"]
    # p_o = 0.6; p_e = 0.7*0.7 + 0.3*0.3 = 0.58 -> kappa = 0.02/0.42
    assert cohen_kappa(a2, b2) == pytest.approx(0.02 / 0.42)


def test_kappa_all_same_label():
    assert cohen_kappa(["y"] * 4, ["y"] * 4) == 1.0


def test_kappa_input_checks():
    with pytest.raises(ValueError):
        cohen_kappa([], [])
    with pytest.raises(ValueError):
        cohen_kappa(["y"], ["y", "n"])


def test_interpret_bands():
    assert interpret(-0.1) == "poor"
    assert interpret(0.5) == "moderate"
    assert interpret(0.85) == "almost perfect"


def _label(gid, who, gold="yes", cat="geography"):
    return ReviewLabel(group_id=gid, annotator=who, gold_correct=gold, translations_equivalent="yes",
                       category=cat, time_sensitive=False)


def test_report_only_uses_shared_items():
    a = [_label("g-1", "a"), _label("g-2", "a", gold="no"), _label("g-3", "a")]
    b = [_label("g-1", "b"), _label("g-2", "b")]
    rep = agreement_report(a, b)
    assert rep["items"] == 2
    assert rep["fields"]["gold_correct"]["percent_agreement"] == 0.5
    assert rep["fields"]["gold_correct"]["disagreements"] == ["g-2"]


def test_labels_round_trip(tmp_path):
    save_label(tmp_path, _label("g-1", "Asha"))
    save_label(tmp_path, _label("g-1", "Asha", gold="no"))
    labels = load_labels(tmp_path, "asha")
    assert len(labels) == 1 and labels[0].gold_correct == "no"
    with pytest.raises(ValueError):
        load_labels(tmp_path, "../..")


def test_stratified_sample_is_deterministic_and_covers_categories():
    groups = [make_group(id=f"geography-{i:03d}") for i in range(1, 11)]
    groups += [make_group(id=f"history-{i:03d}", category="history") for i in range(1, 6)]
    s1, s2 = stratified_sample(groups), stratified_sample(groups)
    assert s1 == s2
    assert sum(x.startswith("geography") for x in s1) == 2
    assert sum(x.startswith("history") for x in s1) == 1
