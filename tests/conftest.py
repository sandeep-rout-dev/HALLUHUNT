import pytest

from halluhunt.dataset.schema import QuestionGroup


def make_group(**overrides) -> QuestionGroup:
    data = {
        "id": "geography-001",
        "category": "geography",
        "questions": {
            "en": "Which is the largest state of India by area?",
            "hi": "क्षेत्रफल के हिसाब से भारत का सबसे बड़ा राज्य कौन सा है?",
            "hinglish": "Area ke hisaab se India ka sabse bada state kaunsa hai?",
        },
        "gold_answer": "Rajasthan",
        "accepted_variants": ["राजस्थान"],
        "answer_type": "entity",
        "sources": [{"url": "https://en.wikipedia.org/wiki/Rajasthan", "title": "Rajasthan - Wikipedia"}],
    }
    data.update(overrides)
    return QuestionGroup.model_validate(data)


@pytest.fixture
def group():
    return make_group()
