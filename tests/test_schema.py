from datetime import date

import pytest
from pydantic import ValidationError

from conftest import make_group
from halluhunt.dataset.schema import Lang, SNIPPET_MAX_CHARS


def test_valid_group(group):
    assert group.question_id(Lang.HINGLISH) == "geography-001-hinglish"
    rows = group.flat_questions()
    assert [r["lang"] for r in rows] == ["en", "hi", "hinglish"]
    assert rows[1]["question"].startswith("क्षेत्रफल")


def test_all_three_languages_required():
    with pytest.raises(ValidationError, match="missing questions for: hinglish"):
        make_group(questions={"en": "Q?", "hi": "प्रश्न?"})


def test_hindi_must_be_devanagari():
    with pytest.raises(ValidationError, match="Devanagari"):
        make_group(questions={"en": "Q?", "hi": "Sabse bada?", "hinglish": "Sabse bada?"})


def test_hinglish_must_be_roman():
    with pytest.raises(ValidationError, match="hinglish question must be in Roman"):
        make_group(questions={"en": "Q?", "hi": "प्रश्न?", "hinglish": "सबसे बड़ा?"})


def test_id_must_match_category():
    with pytest.raises(ValidationError, match="must start with its category"):
        make_group(id="history-001")


def test_bad_id_format():
    with pytest.raises(ValidationError, match="history-007"):
        make_group(id="geography-1")


def test_trap_needs_type_and_no_valid_answer():
    with pytest.raises(ValidationError, match="set together"):
        make_group(is_trap=True)
    with pytest.raises(ValidationError, match="no_valid_answer"):
        make_group(is_trap=True, trap_type="false_premise")
    trap = make_group(is_trap=True, trap_type="false_premise", answer_type="no_valid_answer")
    assert trap.is_trap


def test_verified_needs_date_annotator_and_snippets():
    with pytest.raises(ValidationError, match="verified_on and verified_by"):
        make_group(status="verified")
    with pytest.raises(ValidationError, match="snippet"):
        make_group(status="verified", verified_on=date(2026, 12, 9), verified_by=["A"])
    ok = make_group(
        status="verified", verified_on=date(2026, 12, 9), verified_by=["A"],
        sources=[{"url": "https://en.wikipedia.org/wiki/Rajasthan", "title": "Rajasthan",
                  "snippet": "Rajasthan is the largest Indian state by area."}],
    )
    assert ok.status.value == "verified"


def test_snippet_length_capped():
    with pytest.raises(ValidationError):
        make_group(sources=[{"url": "https://example.org/x", "title": "t", "snippet": "x" * (SNIPPET_MAX_CHARS + 1)}])


def test_rejects_non_http_url():
    with pytest.raises(ValidationError, match="http"):
        make_group(sources=[{"url": "ftp://example.org", "title": "t"}])


def test_unknown_fields_rejected():
    with pytest.raises(ValidationError):
        make_group(colour="blue")
