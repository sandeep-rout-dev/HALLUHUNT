from datetime import date

from conftest import make_group
from halluhunt.dataset.checks import (
    check_balance, check_duplicate_questions, check_parallel_variants, check_politics,
    check_staleness, jaccard, char_ngrams, normalise, run_checks,
)

VERIFIED = dict(status="verified", verified_by=["A"],
                sources=[{"url": "https://example.org/a", "title": "t", "snippet": "s"}])


def codes(issues):
    return sorted(i.code for i in issues)


def test_normalise_strips_punctuation_and_danda():
    assert normalise("  Kaun sa  STATE? ") == "kaun sa state"
    assert normalise("सबसे बड़ा राज्य।") == "सबसे बड़ा राज्य"


def test_exact_duplicate_is_error(group):
    copy = make_group(id="geography-002")
    issues = check_duplicate_questions([group, copy])
    assert {i.code for i in issues} == {"duplicate_question"}
    assert all(i.group_id == "geography-002" for i in issues)


def test_near_duplicate_is_warning(group):
    near = make_group(id="geography-002", questions={
        **{k.value: v for k, v in group.questions.items()},
        "en": "Which is the largest state in India by area?",
    })
    issues = check_duplicate_questions([group, near])
    assert "near_duplicate" in codes(issues)


def test_jaccard_bounds():
    a = char_ngrams("abc def")
    assert jaccard(a, a) == 1.0
    assert jaccard(a, char_ngrams("xyz")) < 0.2


def test_hinglish_equal_to_english(group):
    lazy = make_group(questions={"en": "What is X?", "hi": "X क्या है?", "hinglish": "What is X?"})
    assert codes(check_parallel_variants([group, lazy])) == ["hinglish_equals_english"]


def test_balance_and_trap_share(group):
    issues = check_balance([group])
    assert "category_balance" in codes(issues) and "trap_share" in codes(issues)


def test_stale_and_future(group):
    today = date(2026, 12, 9)
    old = make_group(time_sensitive=True, verified_on=date(2026, 1, 1), **VERIFIED)
    future = make_group(id="geography-002", verified_on=date(2027, 1, 1), **VERIFIED)
    fresh = make_group(id="geography-003", time_sensitive=True, verified_on=date(2026, 12, 1), **VERIFIED)
    assert codes(check_staleness([old, future, fresh, group], today)) == ["future_date", "stale_fact"]


def test_political_terms_flagged(group):
    pol = make_group(id="geography-002", questions={
        "en": "Who won the 2024 election?", "hi": "2024 का चुनाव किसने जीता?", "hinglish": "2024 ka election kisne jeeta?"})
    issues = check_politics([group, pol])
    assert [i.group_id for i in issues] == ["geography-002"]


def test_run_checks_has_summary(group):
    issues = run_checks([group], today=date(2026, 12, 9))
    summary = [i for i in issues if i.code == "summary"][0]
    assert "1 groups (3 questions)" in summary.message


def test_wiki_title_parsing():
    from halluhunt.dataset.checks import wiki_title
    assert wiki_title("https://en.wikipedia.org/wiki/Sri_Vijaya_Puram") == ("en", "Sri Vijaya Puram")
    assert wiki_title("https://hi.wikipedia.org/wiki/%E0%A4%97%E0%A5%8B%E0%A4%B5%E0%A4%BE") == ("hi", "गोवा")
    assert wiki_title("https://en.wikipedia.org/wiki/HIV%2FAIDS#History") == ("en", "HIV/AIDS")
    assert wiki_title("https://pmkisan.gov.in/") is None
