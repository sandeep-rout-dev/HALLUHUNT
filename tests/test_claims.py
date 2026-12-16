from halluhunt.pipeline.claims import extract_claims, split_clauses, split_sentences, Span


def texts(spans):
    return [s.text for s in spans]


def test_sentences_protect_abbreviations_and_decimals():
    t = "Dr. B. R. Ambedkar chaired the committee. The area is 342.2 thousand sq km. It is in India."
    assert texts(split_sentences(t)) == [
        "Dr. B. R. Ambedkar chaired the committee.",
        "The area is 342.2 thousand sq km.",
        "It is in India.",
    ]


def test_sentences_danda_bullets_and_spans():
    t = "PM-KISAN 2019 में शुरू हुई। इसमें 6000 रुपये मिलते हैं।\n- Pehli kisht 2019 mein aayi.\n2) Paisa bank mein aata hai."
    spans = split_sentences(t)
    assert texts(spans) == ["PM-KISAN 2019 में शुरू हुई।", "इसमें 6000 रुपये मिलते हैं।",
                            "Pehli kisht 2019 mein aayi.", "Paisa bank mein aata hai."]
    for s in spans:
        assert t[s.start:s.end] == s.text  # spans point at the original text


def test_clause_split_only_for_full_statements():
    s = Span("The scheme was launched in 2015 and it covers 10 crore families.", 0, 65)
    assert texts(split_clauses(s)) == ["The scheme was launched in 2015", "it covers 10 crore families."]
    lst = Span("It passes through Gujarat and Rajasthan.", 0, 40)
    assert texts(split_clauses(lst)) == ["It passes through Gujarat and Rajasthan."]


def test_hindi_and_hinglish_clause_split():
    hi = Span("योजना 2015 में शुरू हुई और इसमें 5 लाख का कवर मिलता है।", 0, 60)
    assert len(split_clauses(hi)) == 2
    hl = Span("Yojana 2015 mein shuru hui thi aur isme 5 lakh ka cover milta hai.", 0, 70)
    assert len(split_clauses(hl)) == 2


def test_filters_fillers_and_questions():
    ans = "Sure! Great question. The Taj Mahal was built by Shah Jahan. Do you want more details? Hope this helps!"
    cl = extract_claims(ans)
    assert [c.original for c in cl] == ["The Taj Mahal was built by Shah Jahan."]
    all_ = extract_claims(ans, include_uncheckable=True)
    assert any(not c.checkable and c.reason == "question" for c in all_)


def test_pronoun_resolution_keeps_original_span():
    ans = "The Pradhan Mantri Jan Dhan Yojana is a financial inclusion scheme. It was launched on 28 August 2014."
    cl = extract_claims(ans)
    assert cl[1].original == "It was launched on 28 August 2014."
    assert cl[1].text.startswith("Pradhan Mantri Jan Dhan Yojana was launched")
    assert ans[cl[1].start:cl[1].end] == cl[1].original


def test_languages_tagged_per_claim():
    ans = "Rajasthan sabse bada state hai. Its capital is Jaipur. राजस्थान की राजधानी जयपुर है।"
    assert [c.lang for c in extract_claims(ans)] == ["hinglish", "en", "hi"]


def test_realistic_hinglish_answer():
    ans = ("PM Kisan yojana 2019 mein shuru hui thi. Isme kisanon ko saal ke 6000 rupaye milte hain, "
           "jo teen kisht mein aate hain. Ummid hai isse madad milegi!")
    cl = extract_claims(ans)
    assert len(cl) == 2
    assert all(c.lang == "hinglish" for c in cl)
    assert cl[1].signals["number"]


def test_lowercase_pronoun_after_clause_split_is_resolved():
    ans = "Ayushman Bharat PM-JAY gives a cover of 5 lakh rupees, and it covers about 12 crore families."
    cl = extract_claims(ans)
    assert cl[1].original.startswith("it covers")
    assert cl[1].text.startswith("Ayushman Bharat PM-JAY covers")


def test_a_bare_link_is_not_a_claim():
    assert extract_claims("See https://en.wikipedia.org/wiki/Taj_Mahal_2020 and doi 10.9999/not.real.") == []
    assert len(extract_claims("Rajasthan is the largest state (https://en.wikipedia.org/wiki/Rajasthan).")) == 1


def resolved(text, **kw):
    return [c.text for c in extract_claims(text, **kw)]


def test_a_cut_off_clause_gets_its_subject_back():
    assert resolved("INS Vikrant was commissioned in 2022 and was built by the Cochin Shipyard Limited.") == [
        "INS Vikrant was commissioned in 2022", "INS Vikrant was built by the Cochin Shipyard Limited."]
    assert resolved("The uprising started in Meerut and then quickly moved to Delhi.")[1] == (
        "The uprising then quickly moved to Delhi.")


def test_english_articles_are_not_hindi_verbs():
    text = "The conflict involved Indian soldiers and civilians across the many regions of the country."
    assert resolved(text) == [text]


def test_dates_are_never_the_topic():
    out = resolved("The Make in India initiative was launched on September 25, 2014. It was introduced by the Government of India.")
    assert out[1] == "Make in India was introduced by the Government of India."
    assert resolved("The first IIT to be established was IIT Kharagpur. Its campus is in West Bengal.")[1] == (
        "IIT Kharagpur's campus is in West Bengal.")


def test_hindi_and_hinglish_references_use_the_found_subject():
    dam = lambda sentence: "हीराकुंड बाँध"  # noqa: E731
    out = resolved("हीराकुंड बाँध महानदी पर बना है। यह बाँध ओडिशा में है। इसका निर्माण 1957 में पूरा हुआ। यह आंकड़ा सही है।", find_subject=dam)
    assert out[1:] == ["हीराकुंड बाँध ओडिशा में है।", "हीराकुंड बाँध का निर्माण 1957 में पूरा हुआ।", "यह आंकड़ा सही है।"]
    out = resolved("Hirakud Dam Mahanadi par bana hai. Iska nirman 1957 mein poora hua tha.", find_subject=lambda s: "Hirakud Dam")
    assert out[1] == "Hirakud Dam ka nirman 1957 mein poora hua tha."


def test_hindi_initials_do_not_end_a_sentence():
    assert len(resolved("समिति के अध्यक्ष का नाम एल. के. झा था।")) == 1


def test_unsafe_substitutions_are_not_made():
    for first, second in [
        ("Konark Sun Temple was built by King Narasimhadeva.", "He commissioned the temple in the 13th century."),
        ("Bhubaneswar and Rourkela hosted the 2023 Hockey World Cup.", "The tournament took place in January 2023."),
        ("Bhubaneswar hosted the 2023 Hockey World Cup.", "The tournament took place in January 2023."),
        ("Gujarat is the state with the longest coastline.", "This makes Gujarat a significant maritime state."),
        ("Bhubaneswar hosted the 2023 Hockey World Cup.", "It was the first time the event was held in two cities."),
    ]:
        assert resolved(f"{first} {second}")[-1] == second


def test_general_noun_is_filled_in_when_introduced():
    assert resolved("Mawsynram is a village in Meghalaya. This village is very wet.")[1] == "Mawsynram is very wet."
    amend = resolved("संविधान संशोधन 1988 में हुआ। यह संशोधन 1989 में लागू हुआ।", find_subject=lambda s: "संविधान संशोधन")
    assert amend[1] == "संविधान संशोधन 1989 में लागू हुआ।"


def test_joined_initials_do_not_end_a_sentence():
    assert len(resolved("The chairman was Dr. B.R. Ambedkar of Maharashtra.")) == 1
