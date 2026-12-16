import pytest

from halluhunt.pipeline.citations import check_citations
from halluhunt.pipeline.explain import MAX_QUOTE, explain, key_sentence, sensitive_domain
from halluhunt.pipeline.taxonomy import classify, day_months
from halluhunt.pipeline.verify import CONTRADICTED, NEI, SUPPORTED

TAJ = "The Taj Mahal stands in Agra. It was commissioned by Shah Jahan in 1631."


@pytest.mark.parametrize("claim, evidence, want", [
    ("The Taj Mahal was commissioned in 1653.", TAJ, "wrong_date"),
    ("Chandrayaan-3 landed on 21 August 2023.", "It touched down on 23 August 2023.", "wrong_date"),
    ("चंद्रयान-3 21 अगस्त को उतरा।", "यह 23 अगस्त को उतरा।", "wrong_date"),
    ("The scheme gives 8,000 rupees a year.", "Farmers receive ₹6,000 a year.", "wrong_number"),
    ("The Taj Mahal was commissioned by Akbar.", TAJ, "wrong_attribution"),
    ("ताजमहल अकबर ने बनवाया था।", "ताजमहल शाहजहाँ ने बनवाया था।", "wrong_attribution"),
    ("The capital is Port Blair.", "Sri Vijaya Puram, formerly Port Blair, is the capital.", "outdated_fact"),
    ("The Taj Mahal is not in Agra.", TAJ, "other"),
])
def test_mistake_types(claim, evidence, want):
    assert classify(claim, CONTRADICTED, evidence) == want


def test_no_mistake_without_a_contradiction():
    assert classify("The Taj Mahal was built in 1653.", SUPPORTED, TAJ) is None
    assert classify("The Taj Mahal has 400 rooms.", NEI, TAJ) is None
    assert classify("X Yojana pays 500.", NEI, "", unknown_name="X Yojana") == "invented_entity"


def test_citations_decide_the_type():
    for text, want in [("Article 512 of the Constitution protects privacy.", "fake_citation"),
                       ("Murder is punished under IPC Section 302.", "outdated_fact"),
                       ("Murder is punished under BNS Section 302.", "wrong_number")]:
        assert classify(text, SUPPORTED, "", check_citations(text)) == want


def test_day_months_in_both_orders():
    assert day_months("23 August 2023, August 15, 26 जनवरी") == {(23, 8), (15, 8), (26, 1)}


def by_overlap(claim, sentences):
    return [len(set(claim.split()) & set(s.split())) for s in sentences]


def verdict(label, text=TAJ, reason=""):
    return {"label": label, "reason": reason, "evidence": {"title": "Taj Mahal", "text": text} if text else None}


def test_explanation_quotes_the_evidence_word_for_word():
    e = explain("It was commissioned by Akbar.", "en", verdict(CONTRADICTED), rank=by_overlap)
    assert e["quote"] == "It was commissioned by Shah Jahan in 1631." and e["quote"] in TAJ and e["quote"] in e["text"]


def test_explanation_follows_the_claim_language():
    assert "कुछ और" in explain("x", "hi", verdict(CONTRADICTED), rank=by_overlap)["text"]
    assert "kuch aur" in explain("x", "hinglish", verdict(CONTRADICTED), rank=by_overlap)["text"]


def test_missing_evidence_and_unknown_names_are_not_called_false():
    assert "can't say" in explain("x", "en", verdict(NEI, None))["text"]
    e = explain("x", "en", verdict(NEI), unknown_name="PM Yuva Chandra Yojana")
    assert "may not exist, or our sources may not cover it" in e["text"]


def test_quotes_stay_short():
    assert len(key_sentence("x", "word " * 200)) <= MAX_QUOTE


def test_expert_note_for_sensitive_topics():
    assert sensitive_domain("Papaya leaf cures dengue.") == "health"
    assert sensitive_domain("इस धारा में सज़ा का ज़िक्र है।") == "legal"
    assert sensitive_domain("Atal Pension Yojana is for workers.") == "financial"
    assert sensitive_domain("The Taj Mahal is in Agra.") is None
    assert "doctor" in explain("Papaya leaf cures dengue.", "en", verdict(NEI, None))["expert_note"]


def test_quote_shows_the_date_and_survives_abbreviations():
    text = "The party (abbr. RLM) was founded by a group of leaders. It began on 8 August 1942 in Bombay."
    assert key_sentence("It began in 1930.", text, rank=by_overlap) == "It began on 8 August 1942 in Bombay."
    assert key_sentence("Who founded the party", text, rank=by_overlap).startswith("The party (abbr. RLM) was")
