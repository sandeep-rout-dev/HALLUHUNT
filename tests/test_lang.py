from halluhunt.dataset.store import load_groups
from halluhunt.pipeline.lang import detect, detect_answer, normalise_hinglish_word


def test_basic_cases():
    assert detect("Rajasthan is the largest state of India.").lang == "en"
    assert detect("राजस्थान भारत का सबसे बड़ा राज्य है।").lang == "hi"
    assert detect("Rajasthan India ka sabse bada state hai.").lang == "hinglish"
    assert detect("PM Kisan mein kitna paisa milta hai?").lang == "hinglish"


def test_english_with_one_hindi_name_stays_english():
    assert detect("The Pradhan Mantri Jan Dhan Yojana was launched in 2014.").lang == "en"
    assert detect("Lagaan was nominated for an Oscar.").lang == "en"


def test_devanagari_with_english_words_is_hindi():
    assert detect("PM-KISAN योजना में किसान को 6000 रुपये मिलते हैं।").lang == "hi"


def test_variants():
    assert normalise_hinglish_word("nhi") == "nahi"
    assert normalise_hinglish_word("Bohot") == "bahut"
    assert detect("ye scheme bohot acchi h").lang == "hinglish"


def test_explanation_mentions_evidence():
    r = detect("Chandrayaan-3 kab land hua tha?")
    assert r.lang == "hinglish" and "kab" in r.explanation


def test_answer_majority_vote():
    text = "Rajasthan sabse bada state hai. Iska area 342,239 sq km hai. Capital Jaipur hai."
    assert detect_answer(text) == "hinglish"


def test_accuracy_on_our_dataset():
    """All 450 questions carry a language label, so we can measure the detector directly."""
    groups, _ = load_groups()
    total = correct = 0
    misses = []
    for g in groups:
        for lang, text in g.questions.items():
            total += 1
            got = detect(text).lang
            if got == lang.value:
                correct += 1
            else:
                misses.append((g.id, lang.value, got, text))
    acc = correct / total
    print(f"\nlanguage ID accuracy: {acc:.1%} ({correct}/{total})")
    for m in misses:
        print("  miss:", m)
    assert acc >= 0.95


def test_mixed_scripts_are_never_english():
    assert detect("इसका फुल फॉर्म Ayushman Bharat Health Protection Card hai.").lang == "hinglish"
    assert detect("UPI ek digital payment system hai.").lang == "hinglish"
