import pytest

from halluhunt.evaluation.calibrate import Calibrator
from halluhunt.pipeline.checker import Checker
from halluhunt.pipeline.retrieve import Retriever
from halluhunt.pipeline.translit import HybridTransliterator
from halluhunt.pipeline.verify import verify
from test_retrieve import FakeWiki
from test_verify import fake_scorer


class Offline:
    """Stands in for the web: every link and paper is unverified."""

    def check(self, kind, key):
        return "unverified", "offline"


@pytest.fixture
def checker():
    scorer = fake_scorer({("Shah Jahan", "Shah Jahan"): (0.9, 0.08, 0.02), ("Shah Jahan", "Akbar"): (0.02, 0.1, 0.88)})
    wiki = FakeWiki()
    wiki.search_real = wiki.search
    wiki.search = lambda q, lang="en", limit=3: [] if q.startswith('"') else wiki.search_real(q, lang, limit)
    return Checker(retriever=Retriever(wiki=wiki, use_dense=False, use_rerank=False),
                   transliterator=HybridTransliterator(), online=Offline(),
                   ranker=lambda claim, sents: [("Shah Jahan" in s) for s in sents],
                   verifier=lambda c, ev, d: verify(c, ev, d, scorer=scorer))


def test_end_to_end_with_fakes(checker):
    streamed = []
    report = checker.check("The Taj Mahal was commissioned by Shah Jahan. Taj Mahal Akbar ne banwaya tha. Hope this helps!",
                           on_claim=streamed.append)
    first, second = report.claims
    assert [c.verdict["label"] for c in report.claims] == ["supported", "contradicted"] and len(streamed) == 2
    assert report.counts == {"supported": 1, "contradicted": 1, "not_enough_evidence": 0}
    assert first.mistake is None and second.mistake == "wrong_attribution"
    assert second.devanagari == "Taj Mahal Akbar ने बनवाया था."
    assert "kuch aur" in second.explanation["text"] and "Shah Jahan" in second.explanation["quote"]
    assert report.to_dict()["claims"][0]["verdict"]["evidence"]["url"].startswith("https://en.wikipedia.org/")


def test_confidence_only_after_calibration(checker):
    text = "The Taj Mahal was commissioned by Shah Jahan."
    checker.calibrator = None
    assert checker.check(text).claims[0].verdict["confidence"] is None
    checker.calibrator = Calibrator([[1, -1, 0, 0], [-1, 1, 0, 0], [0, 0, 0, 0]], [0, 0, 0], 100)
    assert checker.check(text).claims[0].verdict["confidence"] > 0.9
    assert checker.check_claim(text)[0]["label"] == "supported"


def test_impossible_article_overrides_and_links_are_listed(checker):
    r = checker.check("Article 512 of the Constitution of India protects privacy. Details at https://example.org/x.")
    c = r.claims[0]
    assert c.verdict["label"] == "contradicted" and c.mistake == "fake_citation"
    assert "no Article 512" in c.explanation["text"] and "lawyer" in c.explanation["expert_note"]
    assert [x.status for x in r.citations] == ["not_found", "unverified"]


def test_a_known_subject_is_never_called_invented(checker):
    # Word order merges the names ("Taj Mahal Shimla"), but the Taj Mahal has its own article.
    assert checker.check("Taj Mahal Shimla mein hai.").claims[0].mistake is None


def test_unknown_scheme_is_flagged_but_not_called_false(checker):
    c = checker.check("The Yuva Chandra Pension Yojana was launched by the government.").claims[0]
    assert c.verdict["label"] == "not_enough_evidence" and c.mistake == "invented_entity"
    assert "Yuva Chandra Pension Yojana" in c.explanation["text"]


def test_names_run_together_are_not_called_unknown(checker):
    class P:
        about_subject = False
        text = "The 2023 Hockey World Cup was held in Odisha."

    assert checker._unknown_name("2023 Hockey World Cup Odisha ke Bhubaneswar mein hua tha.", [P]) is None
