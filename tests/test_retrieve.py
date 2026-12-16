from halluhunt.pipeline.retrieve import Retriever, build_queries, content_words, rrf, split_passages


class FakeWiki:
    pages = {
        ("en", "Taj Mahal"): "The Taj Mahal is an ivory-white marble mausoleum in Agra. It was commissioned in 1631 by "
                             "the Mughal emperor Shah Jahan. It houses the tomb of Mumtaz Mahal. Construction took about 22 years.",
        ("en", "Agra"): "Agra is a city on the banks of the Yamuna river. It is in the state of Uttar Pradesh. "
                        "The city is famous for the Taj Mahal and Agra Fort. Its population is over 1.5 million.",
        ("hi", "ताजमहल"): "ताजमहल आगरा में स्थित एक मकबरा है। इसे मुग़ल बादशाह शाहजहाँ ने बनवाया था। यह यमुना नदी के किनारे है।",
    }

    def __init__(self):
        self.queries = []

    def search(self, query, lang="en", limit=3):
        self.queries.append((lang, query))
        return [t for (l, t) in self.pages if l == lang]

    def extracts(self, titles, lang="en"):
        return {t: self.pages[(lang, t)] for t in titles}

    def first_existing(self, titles, lang="en"):
        return next(((t, t) for t in titles if (lang, t) in self.pages), None)

    def counterpart(self, title, lang, to):
        return {"ताजमहल": "Taj Mahal"}.get(title)

    @staticmethod
    def url(title, lang="en"):
        return f"https://{lang}.wikipedia.org/wiki/{title}"


def test_content_words_drop_function_words_in_all_three_languages():
    assert content_words("Taj Mahal kis Mughal badshah ne banwaya tha?") == ["Taj", "Mahal", "Mughal", "badshah"]  # Hindi verbs dropped from searches
    assert content_words("ताजमहल किसने बनवाया था?") == ["ताजमहल", "बनवाया"]
    assert content_words("The Taj Mahal was built in 1631.") == ["Taj", "Mahal", "built", "1631"]


def test_queries_per_language():
    assert build_queries("The Taj Mahal was built by Shah Jahan.") == [("en", "Taj Mahal built Shah Jahan")]
    q = dict(build_queries("Taj Mahal Shah Jahan ne banwaya tha", devanagari="Taj Mahal Shah Jahan ने बनवाया था"))
    assert q["en"].startswith("Taj Mahal Shah Jahan") and "बनवाया" in q["hi"]
    assert [l for l, _ in build_queries("ताजमहल शाहजहाँ ने बनवाया था।")] == ["hi"]


def test_split_passages_overlap():
    text = "One is here. Two is here. Three is here. Four is here. Five is here."
    ps = split_passages(text, size=3, stride=2)
    assert ps[0].startswith("One") and ps[1].startswith("Three")


def test_rrf_rewards_agreement():
    s = rrf([[0, 1, 2], [1, 0, 2]])
    assert s[0] == s[1] > s[2]


def test_retriever_bm25_only_finds_the_right_passage():
    wiki = FakeWiki()
    r = Retriever(wiki=wiki, use_dense=False, use_rerank=False)
    top = r("The Taj Mahal was commissioned by Shah Jahan in 1631.", top_k=1)
    assert top[0].title == "Taj Mahal" and "Shah Jahan" in top[0].text
    assert top[0].url.endswith("Taj Mahal") and "bm25" in top[0].scores


def test_hindi_claim_searches_hindi_wikipedia():
    wiki = FakeWiki()
    top = Retriever(wiki=wiki, use_dense=False, use_rerank=False)("ताजमहल शाहजहाँ ने बनवाया था।", top_k=1)
    assert ("hi", "ताजमहल शाहजहाँ बनवाया") in wiki.queries
    assert top[0].lang == "hi"


def test_split_passages_covers_last_sentence():
    text = "One is here. Two is here. Three is here. Four is here."
    assert split_passages(text, size=3, stride=2)[-1].endswith("Four is here.")


def test_search_relaxes_query_when_nothing_matches():
    class PickyWiki(FakeWiki):
        def search(self, query, lang="en", limit=3):
            self.queries.append((lang, query))
            return ["Taj Mahal"] if query == "Taj Mahal Shah Jahan" else []

    wiki = PickyWiki()
    titles = Retriever(wiki=wiki, use_dense=False, use_rerank=False).search("Taj Mahal commissioned Shah Jahan", "en")
    assert titles == ["Taj Mahal"]
    assert [q for _, q in wiki.queries] == ["Taj Mahal commissioned Shah Jahan", "Taj Mahal Shah Jahan"]


def test_subject_candidates_in_all_three_languages():
    from halluhunt.pipeline.retrieve import subject_candidates
    assert subject_candidates("Taj Mahal Akbar ne banwaya tha.") == ["Taj Mahal Akbar", "Taj Mahal", "Taj"]
    assert subject_candidates("The Taj Mahal was built.")[-2:] == ["Taj Mahal", "Taj"]
    assert "ताजमहल" in subject_candidates("ताजमहल अकबर ने बनवाया था।")


def test_subject_article_is_fetched_even_if_search_misses_it():
    class Misses(FakeWiki):
        def search(self, query, lang="en", limit=3):
            return ["Agra"] if lang == "en" else []

    cands = Retriever(wiki=Misses(), use_dense=False, use_rerank=False).candidates("Taj Mahal Akbar ne banwaya tha.")
    assert {p.title for p in cands if p.about_subject} == {"Taj Mahal"}
    assert {p.title for p in cands if not p.about_subject} == {"Agra"}


def test_evidence_must_mention_the_subject():
    from halluhunt.pipeline.retrieve import mentions
    assert mentions("यह ताज महल की आकृति पर बना है।", ("ताजमहल",))
    assert not mentions("इसका निर्माण अकबर ने शुरू करवाया था।", ("ताजमहल",))

    class Tomb(FakeWiki):
        pages = {**FakeWiki.pages, ("en", "Akbar's tomb"): "Akbar himself began its construction during his own lifetime near Agra."}

    cands = Retriever(wiki=Tomb(), use_dense=False, use_rerank=False).candidates("Taj Mahal Akbar ne banwaya tha.")
    assert "Akbar's tomb" not in {p.title for p in cands}


def test_reference_lists_are_not_evidence():
    text = ("Bhagat Singh was an Indian revolutionary executed in Lahore in 1931.\n\n== Legacy ==\n"
            "He is remembered across India as a symbol of courage.\n\n== Bibliography ==\n"
            "Singh, Bhagat (2007). Bhagat Singh: ideas on freedom, liberty and revolution. Gurgaon.\n")
    joined = " ".join(split_passages(text))
    assert "executed" in joined and "courage" in joined and "Gurgaon" not in joined
    assert "किताब" not in " ".join(split_passages("गोवा भारत का एक बहुत सुंदर और छोटा सा राज्य है।\n\n== सन्दर्भ ==\n"
                                                  "यह एक किताब का नाम है जो यहाँ नहीं आना चाहिए, बिल्कुल नहीं।\n"))


def test_subject_of_a_sentence_but_not_a_possessor():
    class W(FakeWiki):
        def first_existing(self, titles, lang="en"):
            return next(((t, t) for t in titles if t in {"Taj Mahal", "भारत", "ताजमहल"}), None)

    r = Retriever(wiki=W(), use_dense=False, use_rerank=False)
    assert r.subject("Taj Mahal Shah Jahan ne banwaya tha.") == "Taj Mahal"
    assert r.subject("ताजमहल आगरा में है।") == "ताजमहल"
    assert r.subject("भारत का सबसे बड़ा बाँध हीराकुंड है।") is None


def test_subject_is_none_when_the_name_is_incomplete_or_the_doer():
    class W(FakeWiki):
        def first_existing(self, titles, lang="en"):
            known = {"Gandhi", "Mid Day", "Article", "Ayushman", "Naya", "Quit India Movement", "UPI", "Gujarat"}
            return next(((t, t) for t in titles if t in known), None)

    subject = Retriever(wiki=W(), use_dense=False, use_rerank=False).subject
    assert subject("Quit India Movement 8 August 1942 ko shuru hua tha.") == "Quit India Movement"
    assert subject("UPI 2016 mein launch hua tha.") == "UPI"
    for s in ["Gandhi ne yeh yojana shuru ki thi.", "Mid Day Meal scheme ka naya naam PM POSHAN hai.", "Naya kanoon 2019 mein aaya.",
              "Article 512 mein kaha gaya hai.", "Ayushman card 2018 mein aaya tha.", "Gujarat and Goa are states."]:
        assert subject(s) is None, s


def test_context_gives_a_vague_claim_the_right_article():
    class Vague(FakeWiki):
        pages = {**FakeWiki.pages, ("en", "Chess"): "The chess tournament was finished in 1631 after many long and slow games."}

        def search(self, query, lang="en", limit=3):
            return [t for (l, t) in self.pages if l == lang and t.split()[0] in query] or (["Chess"] if lang == "en" else [])

    r = Retriever(wiki=Vague(), use_dense=False, use_rerank=False)
    ctx = r.context("ताजमहल किसने बनवाया?", "ताजमहल शाहजहाँ ने बनवाया था।")
    assert ctx == [("hi", "ताजमहल"), ("en", "Taj Mahal")]
    assert {p.title for p in r.candidates("The work was finished in 1631.", context=ctx)} == {"ताजमहल", "Taj Mahal"}
    assert {p.title for p in r.candidates("The work was finished in 1631.")} == {"Chess"}


def test_a_bare_number_is_not_searched():
    assert [l for l, _ in build_queries("आवेदन का जवाब 30 दिनों में देना ज़रूरी है।")] == ["hi"]
