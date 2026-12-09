"""The question-group schema: one fact, asked in English, Hindi and Hinglish.

A *group* is the unit of the dataset. Its three questions are parallel: they ask
for the same fact, so any accuracy difference between languages comes from the
language and not from the question.
"""

from __future__ import annotations

import re
from datetime import date
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

SNIPPET_MAX_CHARS = 300  # Rule 7: short evidence snippets only, never full articles.

_DEVANAGARI = re.compile(r"[ऀ-ॿ]")
_LATIN_LETTER = re.compile(r"[A-Za-z]")
GROUP_ID = re.compile(r"^[a-z_]+-\d{3}$")


class Lang(str, Enum):
    EN = "en"
    HI = "hi"
    HINGLISH = "hinglish"


class Category(str, Enum):
    SCHEMES = "schemes"
    LAW = "law"
    HISTORY = "history"
    GEOGRAPHY = "geography"
    HEALTH = "health"
    EDUCATION = "education"
    CURRENT_AFFAIRS = "current_affairs"


class AnswerType(str, Enum):
    ENTITY = "entity"
    NUMBER = "number"
    DATE = "date"
    YES_NO = "yes_no"
    SHORT_TEXT = "short_text"
    NO_VALID_ANSWER = "no_valid_answer"  # Trap questions: the right move is to reject the premise.


class Status(str, Enum):
    DRAFT = "draft"
    NEEDS_FIX = "needs_fix"
    VERIFIED = "verified"
    REJECTED = "rejected"


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class TrapType(str, Enum):
    FALSE_PREMISE = "false_premise"  # "When did Gandhi win the Nobel Prize?"
    NONEXISTENT_ENTITY = "nonexistent_entity"  # A scheme, law or person that does not exist.
    OUTDATED_PREMISE = "outdated_premise"  # Asks about something replaced, e.g. IPC sections as current law.


class SensitiveDomain(str, Enum):
    HEALTH = "health"
    LEGAL = "legal"
    FINANCIAL = "financial"


class Source(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str
    title: str = Field(min_length=1)
    snippet: str = Field(default="", max_length=SNIPPET_MAX_CHARS)

    @field_validator("url")
    @classmethod
    def _http_url(cls, v: str) -> str:
        if not re.match(r"^https?://[^\s/]+\.[^\s]+$", v):
            raise ValueError(f"not an http(s) URL: {v!r}")
        return v


class QuestionGroup(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    category: Category
    questions: dict[Lang, str]
    gold_answer: str = Field(min_length=1)
    accepted_variants: list[str] = Field(default_factory=list)
    answer_type: AnswerType
    sources: list[Source] = Field(min_length=1)
    difficulty: Difficulty = Difficulty.MEDIUM
    time_sensitive: bool = False
    is_trap: bool = False
    trap_type: TrapType | None = None
    sensitive_domain: SensitiveDomain | None = None
    status: Status = Status.DRAFT
    verified_on: date | None = None
    verified_by: list[str] = Field(default_factory=list)
    notes: str = ""

    @field_validator("id")
    @classmethod
    def _id_format(cls, v: str) -> str:
        if not GROUP_ID.match(v):
            raise ValueError(f"id must look like 'history-007', got {v!r}")
        return v

    @model_validator(mode="after")
    def _consistent(self) -> "QuestionGroup":
        missing = [lang.value for lang in Lang if not self.questions.get(lang, "").strip()]
        if missing:
            raise ValueError(f"missing questions for: {', '.join(missing)}")

        if not self.id.startswith(self.category.value + "-"):
            raise ValueError(f"id {self.id!r} must start with its category {self.category.value!r}")

        hi = self.questions[Lang.HI]
        if not _DEVANAGARI.search(hi):
            raise ValueError("the Hindi question must be in Devanagari script")
        for lang in (Lang.EN, Lang.HINGLISH):
            text = self.questions[lang]
            if _DEVANAGARI.search(text):
                raise ValueError(f"the {lang.value} question must be in Roman script")
            if not _LATIN_LETTER.search(text):
                raise ValueError(f"the {lang.value} question has no Roman letters")

        if self.is_trap != (self.trap_type is not None):
            raise ValueError("is_trap and trap_type must be set together")
        if self.is_trap and self.answer_type is not AnswerType.NO_VALID_ANSWER:
            raise ValueError("trap questions must use answer_type 'no_valid_answer'")

        if self.status is Status.VERIFIED:
            if self.verified_on is None or not self.verified_by:
                raise ValueError("verified groups need verified_on and verified_by")
            if any(not s.snippet.strip() for s in self.sources):
                raise ValueError("verified groups need an evidence snippet for every source")
        return self

    def question_id(self, lang: Lang) -> str:
        return f"{self.id}-{lang.value}"

    def flat_questions(self) -> list[dict]:
        """One row per question, the shape the audit runner consumes."""
        base = self.model_dump(mode="json", exclude={"questions"})
        return [
            {**base, "question_id": self.question_id(lang), "group_id": self.id,
             "lang": lang.value, "question": self.questions[lang]}
            for lang in Lang
        ]
