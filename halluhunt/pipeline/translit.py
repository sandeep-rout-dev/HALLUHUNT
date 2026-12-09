"""Hinglish (romanised Hindi) -> Devanagari, three interchangeable strategies.

- ModelTransliterator: a seq2seq model rewrites the whole sentence.
- HybridTransliterator (default): names, numbers and English words stay in
  Latin script; common Hindi words come from a dictionary; only the remaining
  Hindi-looking words go to the model, one word at a time.
- Identity: no change (the "no Indic handling" ablation).

Why the hybrid: in Hinglish, names and technical terms are already in English
("Taj Mahal", "PM Kisan"). Whole-sentence models mangle them ("आज महल"),
and those are exactly the words retrieval needs.
"""

from __future__ import annotations

import json
import os
import re
from functools import lru_cache
from typing import Protocol

from .hindi_dict import ROMAN_TO_DEVANAGARI
from .lang import is_hindi_roman, normalise_hinglish_word

DEFAULT_MODEL = "ar5entum/marianMT_bi_dev_rom_tl"
_WORD = re.compile(r"[A-Za-z][A-Za-z']*|[^A-Za-z]+")
# Endings that are common in Hindi words and rare in English ones.
_HINDI_SHAPE = re.compile(r"(?:iye|aya|aye|wala|wali|wale|kar|kara|kari|iya|ion|aa|ee|oo|on|en|in|ein|ai|aon)$")


class Transliterator(Protocol):
    name: str

    def __call__(self, texts: list[str]) -> list[str]: ...


class Identity:
    name = "identity"

    def __call__(self, texts: list[str]) -> list[str]:
        return list(texts)


class ModelTransliterator:
    """Whole-sentence seq2seq transliteration, batched, with an in-memory cache."""

    def __init__(self, model_id: str = DEFAULT_MODEL, batch_size: int = 16, beams: int = 1):
        self.name = f"model:{model_id.split('/')[-1]}"
        self.model_id, self.batch_size, self.beams = model_id, batch_size, beams
        self._cache: dict[str, str] = {}
        self._tok = self._model = None

    def _load(self):
        if self._model is None:
            from huggingface_hub import snapshot_download
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer, PreTrainedTokenizerFast

            path = snapshot_download(self.model_id)
            tok_json = os.path.join(path, "tokenizer.json")
            if os.path.exists(tok_json):  # transformers 5 can't rebuild some old tokenizers; load the file directly
                tok = PreTrainedTokenizerFast(tokenizer_file=tok_json)
                specials = json.load(open(os.path.join(path, "special_tokens_map.json"), encoding="utf-8"))
                tok.add_special_tokens({k: (v["content"] if isinstance(v, dict) else v)
                                        for k, v in specials.items() if k != "additional_special_tokens"})
            else:
                tok = AutoTokenizer.from_pretrained(path)
            self._tok, self._model = tok, AutoModelForSeq2SeqLM.from_pretrained(path).eval()
        return self._tok, self._model

    def __call__(self, texts: list[str]) -> list[str]:
        todo = [t for t in dict.fromkeys(texts) if t not in self._cache]
        if todo:
            import torch

            tok, model = self._load()
            for i in range(0, len(todo), self.batch_size):
                batch = todo[i : i + self.batch_size]
                enc = tok(batch, return_tensors="pt", padding=True, truncation=True, max_length=128)
                enc.pop("token_type_ids", None)
                with torch.inference_mode():
                    out = model.generate(**enc, max_new_tokens=160, num_beams=self.beams)
                for src, ids in zip(batch, out):
                    self._cache[src] = tok.decode(ids, skip_special_tokens=True).strip()
        return [self._cache[t] for t in texts]


ENGLISH_ZIPF_CUTOFF = 3.0  # Zipf 3 = about once per million words; everyday English is above, romanised Hindi below


@lru_cache(maxsize=50_000)
def english_zipf(word: str) -> float | None:
    try:
        from wordfreq import zipf_frequency
    except ImportError:
        return None
    return zipf_frequency(word, "en")


def looks_hindi(word: str) -> bool:
    """A lower-case word is treated as romanised Hindi if it is in our lexicon, or if it is rare in English."""
    w = word.lower()
    if is_hindi_roman(w) or normalise_hinglish_word(w) in ROMAN_TO_DEVANAGARI:
        return True
    z = english_zipf(w)
    if z is None:  # wordfreq not installed: fall back to typical Hindi word endings
        return bool(_HINDI_SHAPE.search(w))
    return z < ENGLISH_ZIPF_CUTOFF


class HybridTransliterator:
    """Dictionary for common words, model for unknown Hindi-looking words, Latin kept for the rest."""

    def __init__(self, fallback: Transliterator | None = None):
        self.fallback = fallback
        self.name = "hybrid" + (f"+{fallback.name}" if fallback else "")

    def plan(self, text: str) -> list[tuple[str, str]]:
        """Split into (piece, action) with action in keep | dict | model. Exposed for tests and the UI."""
        out = []
        first_word = True
        for piece in _WORD.findall(text):
            if not piece[0].isalpha():
                out.append((piece, "keep"))
                if re.search(r"[.!?।]", piece):
                    first_word = True
                continue
            in_dict = normalise_hinglish_word(piece) in ROMAN_TO_DEVANAGARI or piece.lower() in ROMAN_TO_DEVANAGARI
            # A capital letter mid-sentence marks a name ("PM Kisan"); at the start it is just capitalisation ("Kya").
            name_like = piece.isupper() or (piece[0].isupper() and not first_word)
            if in_dict and not name_like:
                out.append((piece, "dict"))
            elif name_like or piece[0].isupper() or not looks_hindi(piece):
                out.append((piece, "keep"))  # name, acronym or English word
            else:
                out.append((piece, "model"))
            first_word = False
        return out

    def __call__(self, texts: list[str]) -> list[str]:
        plans = [self.plan(t) for t in texts]
        unknown = sorted({p for plan in plans for p, a in plan if a == "model"})
        mapped = dict(zip(unknown, self.fallback(unknown))) if (self.fallback and unknown) else {}
        # The model is bidirectional and sometimes returns Latin or half-Latin ("Udघटन"). A wrong conversion
        # is worse than none, so only fully-Devanagari outputs are used.
        mapped = {k: v for k, v in mapped.items() if re.fullmatch(r"[ऀ-ॣ०-ॿ]+", v.strip())}
        results = []
        for plan in plans:
            parts = []
            for piece, action in plan:
                if action == "dict":
                    w = piece.lower()
                    parts.append(ROMAN_TO_DEVANAGARI.get(w) or ROMAN_TO_DEVANAGARI[normalise_hinglish_word(w)])
                elif action == "model":
                    parts.append(mapped.get(piece, piece))
                else:
                    parts.append(piece)
            results.append("".join(parts))
        return results


@lru_cache(maxsize=1)
def default_transliterator() -> Transliterator:
    return HybridTransliterator(fallback=ModelTransliterator())
