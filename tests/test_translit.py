from halluhunt.pipeline.translit import HybridTransliterator, Identity


class FakeModel:
    name = "fake"

    def __init__(self):
        self.seen = []

    def __call__(self, texts):
        self.seen += texts
        return ["शब्द" for t in texts]  # any fully-Devanagari output


def test_hybrid_keeps_names_and_numbers():
    tr = HybridTransliterator()
    assert tr(["Taj Mahal kis Mughal badshah ne banwaya tha?"]) == ["Taj Mahal किस Mughal बादशाह ने बनवाया था?"]
    assert tr(["PM Kisan mein saal ke 6000 rupaye milte hain"]) == ["PM Kisan में साल के 6000 रुपये मिलते हैं"]


def test_hybrid_handles_spelling_variants():
    assert HybridTransliterator()(["ye scheme bohot acchi h"])[0].startswith("ये scheme बहुत")


def test_only_unknown_hindi_words_reach_the_model():
    fake = FakeModel()
    out = HybridTransliterator(fallback=fake)(["Rajasthan sabse vishaal rajya hai", "computer mein dekhiye"])
    assert sorted(set(fake.seen)) == ["dekhiye", "vishaal"]  # rare in English -> Hindi; "computer" is English
    assert out[1] == "computer में शब्द"


def test_half_latin_model_output_is_rejected():
    class Messy:
        name = "messy"

        outputs = {"manata": "Manata", "udghatan": "Udघटन", "dekhiye": "देखिए"}

        def __call__(self, texts):
            return [self.outputs[t] for t in texts]

    out = HybridTransliterator(fallback=Messy())(["manata udghatan dekhiye"])
    assert out == ["manata udghatan देखिए"]


def test_rare_english_check():
    from halluhunt.pipeline.translit import looks_hindi
    assert looks_hindi("manata") and looks_hindi("udghatan")
    assert not looks_hindi("summit") and not looks_hindi("building")


def test_sentence_start_capital_is_not_a_name():
    assert HybridTransliterator()(["Kya PM Kisan sahi hai?"]) == ["क्या PM Kisan सही है?"]


def test_plan_explains_each_word():
    plan = dict((w, a) for w, a in HybridTransliterator().plan("Konark Sun Temple kis raja ne banwaya?") if w.strip())
    assert plan["Konark"] == "keep" and plan["raja"] == "dict" and plan["banwaya"] == "dict"


def test_identity():
    assert Identity()(["kya hai"]) == ["kya hai"]
