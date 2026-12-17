from halluhunt.pipeline.retrieve import Passage
from halluhunt.pipeline.verify import CONTRADICTED, NEI, SUPPORTED, numbers_clash, verify

TAJ = Passage("The Taj Mahal is a mausoleum in Agra. It was commissioned in 1631 by Shah Jahan. "
              "Construction took about 22 years.", "Taj Mahal", "en", "https://en.wikipedia.org/wiki/Taj_Mahal")


def fake_scorer(table):
    """Scores by keyword: returns the first matching row's probabilities for each (premise, hypothesis)."""
    def score(pairs):
        out = []
        for premise, hyp in pairs:
            row = {"entailment": 0.05, "neutral": 0.9, "contradiction": 0.05}
            for (p_kw, h_kw), probs in table.items():
                if p_kw in premise and h_kw in hyp:
                    row = dict(zip(["entailment", "neutral", "contradiction"], probs))
                    break
            out.append(row)
        return out
    return score


def test_numbers_clash_is_strict():
    assert numbers_clash("launched in 2019", "It was launched in 2018.")
    assert not numbers_clash("launched in 2019", "It was launched in February 2019.")
    assert not numbers_clash("launched in 2019", "It was launched by the government.")  # missing != different
    assert not numbers_clash("gives 6,000 rupees", "farmers get 6000 per year")


def test_supported():
    v = verify("Shah Jahan commissioned the Taj Mahal.", [TAJ],
               scorer=fake_scorer({("Shah Jahan", "Shah Jahan"): (0.93, 0.05, 0.02)}))
    assert v.label == SUPPORTED and "Shah Jahan" in v.evidence.text and v.evidence.url.endswith("Taj_Mahal")


def test_contradicted_by_nli():
    v = verify("Akbar commissioned the Taj Mahal.", [TAJ],
               scorer=fake_scorer({("Shah Jahan", "Akbar"): (0.02, 0.08, 0.90)}))
    assert v.label == CONTRADICTED and v.contra >= 0.9


def test_contradicted_by_numbers_when_nli_unsure():
    v = verify("The Taj Mahal was commissioned in 1653.", [TAJ],
               scorer=fake_scorer({("1631", "1653"): (0.30, 0.40, 0.30)}))
    assert v.label == CONTRADICTED and v.numbers_clash and "1653" in v.reason


def test_not_enough_evidence():
    v = verify("The Taj Mahal has 400 rooms.", [TAJ], scorer=fake_scorer({}))
    assert v.label == NEI
    assert verify("x", [], scorer=fake_scorer({})).reason == "no evidence found"


def test_hinglish_uses_more_decisive_version():
    table = {("Shah Jahan", "ने"): (0.88, 0.1, 0.02)}  # only the Devanagari version is understood
    v = verify("Taj Mahal Shah Jahan ne banwaya tha", [TAJ], "Taj Mahal Shah Jahan ने बनवाया था",
               scorer=fake_scorer(table))
    assert v.label == SUPPORTED


def test_numbers_of_different_kinds_do_not_clash():
    assert not numbers_clash("The Taj Mahal has 400 rooms.", "It was commissioned in 1631.")
    assert numbers_clash("It took 30 years to build.", "Construction took about 22 years.")


FILM = Passage("Akbar directed the film Taj Mahal.", "Akbar Khan (director)", "en", "https://en.wikipedia.org/wiki/X")
CONFLICT = {("Shah Jahan", "Akbar"): (0.02, 0.02, 0.96), ("directed", "Akbar"): (0.98, 0.01, 0.01)}


def test_conflict_trusts_the_article_about_the_subject():
    own = Passage(TAJ.text, TAJ.title, TAJ.lang, TAJ.url, about_subject=True)
    v = verify("Akbar built the Taj Mahal.", [FILM, own], scorer=fake_scorer(CONFLICT))
    assert v.label == CONTRADICTED and v.evidence.title == "Taj Mahal"


def test_unresolved_conflict_is_not_enough_evidence():
    v = verify("Akbar built the Taj Mahal.", [FILM, TAJ], scorer=fake_scorer(CONFLICT))
    assert v.label == NEI and "disagrees" in v.reason


def test_numbers_are_compared_by_what_they_count():
    lake = "The lake has a surface area of 250 km2 and 2 islands."
    assert not numbers_clash("Loktak Lake mein 300 naav hain", lake)
    assert numbers_clash("It covers 300 km", "It covers 250 km")
    assert numbers_clash("Har saal 8000 rupaye milte hain", "किसानों को हर साल 6,000 रुपये मिलते हैं")
    assert not numbers_clash("₹5 lakh ka cover", "health cover of ₹5 lakh per family")


def test_quotes_the_most_relevant_of_near_equal_passages():
    a = Passage("Shah Jahan is listed here.", "Side page", "en", "https://en.wikipedia.org/wiki/S", {"rerank": 0.2})
    b = Passage(TAJ.text, TAJ.title, TAJ.lang, TAJ.url, {"rerank": 0.9})
    v = verify("Shah Jahan commissioned the Taj Mahal.", [a, b], scorer=fake_scorer({
        ("listed", "Shah"): (0.99, 0.01, 0.0), ("commissioned", "Shah"): (0.97, 0.03, 0.0)}))
    assert v.label == SUPPORTED and v.evidence.title == "Taj Mahal"


def test_an_off_topic_passage_cannot_support_a_claim():
    paper = Passage("NRC is a daily newspaper published in the Netherlands.", "NRC (newspaper)", "en", "u",
                    scores={"rerank": 0.05})
    score = fake_scorer({("NRC", "NRC"): (0.95, 0.04, 0.01)})
    assert verify("Naya kanoon NRC hai.", [paper], scorer=score).label == NEI
    paper.scores["rerank"] = 0.9
    assert verify("Naya kanoon NRC hai.", [paper], scorer=score).label == SUPPORTED
