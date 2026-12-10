from halluhunt.pipeline.checker import Checker
from halluhunt.pipeline.retrieve import Retriever
from halluhunt.pipeline.translit import HybridTransliterator
from test_retrieve import FakeWiki
from test_verify import fake_scorer
from halluhunt.pipeline.verify import verify


def test_end_to_end_with_fakes():
    scorer = fake_scorer({("Shah Jahan", "Shah Jahan"): (0.9, 0.08, 0.02), ("Shah Jahan", "Akbar"): (0.02, 0.1, 0.88)})
    checker = Checker(retriever=Retriever(wiki=FakeWiki(), use_dense=False, use_rerank=False),
                      transliterator=HybridTransliterator(),
                      verifier=lambda c, ev, d: verify(c, ev, d, scorer=scorer))
    streamed = []
    report = checker.check("The Taj Mahal was commissioned by Shah Jahan. Taj Mahal Akbar ne banwaya tha. Hope this helps!",
                           on_claim=streamed.append)
    labels = [c.verdict["label"] for c in report.claims]
    assert labels == ["supported", "contradicted"]
    assert report.counts == {"supported": 1, "contradicted": 1, "not_enough_evidence": 0}
    assert report.claims[1].devanagari == "Taj Mahal Akbar ने बनवाया था."
    assert len(streamed) == 2
    d = report.to_dict()
    assert d["claims"][0]["verdict"]["evidence"]["url"].startswith("https://en.wikipedia.org/")
