"""Language ID for English, Hindi (Devanagari) and Hinglish (romanised, code-mixed).

Off-the-shelf language detectors see Roman script and say "English", so we do
it in two layers:

1. Script: any real amount of Devanagari means Hindi.
2. Lexicon: among Roman words, count those that are romanised Hindi
   ("hai", "kitna", "mein", ...). Two or more, or at least 20% of the words,
   means Hinglish.

It is simple, fast and explainable, and we measure it on our 450 labelled
questions (tests/test_lang.py).
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from .lexicon import ENGLISH_STOP, HINDI_ROMAN, VARIANT_TO_CANON

# Devanagari letters and signs, excluding the danda (। U+0964) and double danda (॥ U+0965) punctuation.
_TOKEN = re.compile(r"[ऀ-ॣ०-ॿ]+|[A-Za-z][A-Za-z']*|\d+(?:[.,]\d+)*")
_DEVANAGARI = re.compile(r"[ऀ-ॿ]")


@dataclass
class LangResult:
    lang: str  # "en" | "hi" | "hinglish"
    devanagari_share: float
    hindi_roman_words: list[str]
    roman_words: int

    @property
    def explanation(self) -> str:
        if self.lang == "hi":
            return f"{self.devanagari_share:.0%} of letters are Devanagari"
        if self.lang == "hinglish":
            return f"romanised Hindi words: {', '.join(self.hindi_roman_words[:6])}"
        return "Roman script with no romanised-Hindi markers"


def tokens(text: str) -> list[str]:
    return _TOKEN.findall(unicodedata.normalize("NFC", text))


def normalise_hinglish_word(word: str) -> str:
    w = word.lower()
    return VARIANT_TO_CANON.get(w, w)


def is_hindi_roman(word: str) -> bool:
    w = word.lower()
    if w in ENGLISH_STOP and w not in HINDI_ROMAN:
        return False
    return w in HINDI_ROMAN or normalise_hinglish_word(w) in HINDI_ROMAN


def detect(text: str) -> LangResult:
    letters = [c for c in text if c.isalpha()]
    dev = sum(1 for c in letters if _DEVANAGARI.match(c))
    share = dev / len(letters) if letters else 0.0
    roman = [t for t in tokens(text) if t[0].isascii() and t[0].isalpha()]
    hindi_words = [t for t in roman if is_hindi_roman(t)]

    if share >= 0.3:
        lang = "hi"
    elif len(hindi_words) >= 2 or (roman and len(hindi_words) / len(roman) >= 0.2) or share >= 0.1:
        lang = "hinglish"
    else:
        lang = "en"
    return LangResult(lang, share, hindi_words, len(roman))


def detect_answer(text: str) -> str:
    """Language of a whole answer: majority over sentences, so one quoted name doesn't flip it."""
    from collections import Counter

    parts = [p for p in re.split(r"(?<=[.!?।])\s+|\n+", text) if p.strip()]
    if not parts:
        return "en"
    votes = Counter(detect(p).lang for p in parts)
    return votes.most_common(1)[0][0]
