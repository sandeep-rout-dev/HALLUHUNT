"""Collect real chatbot answers from models running locally in Ollama (free, no API key)."""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path

import httpx

from halluhunt.dataset.agreement import stratified_sample
from halluhunt.dataset.schema import Lang
from halluhunt.dataset.store import load_groups

from .claimset import Answer, load_answers, save_answers

OLLAMA = "http://localhost:11434"
SYSTEM = ("Answer in the same language and script as the question. Reply in 2 to 4 short factual sentences of plain "
          "text, with no lists or headings.")


# Left to themselves both models answered only 7 of 32 Hinglish questions in Hinglish (17 in Hindi script, 8 in
# English), which left almost no Hinglish claims to test the checker on. So for Hinglish we ask explicitly.
HINGLISH = (" The question is in Hinglish: Hindi written in English letters. Reply in Hinglish too, using only English "
            "letters, for example: 'Yeh yojana 2015 mein shuru hui thi.' Do not use Devanagari and do not reply in English.")


def ask(client: httpx.Client, model: str, question: str, system: str = SYSTEM) -> str:
    """One answer, or "" if the model gave nothing usable."""
    body = {"model": model, "stream": False, "options": {"temperature": 0.3, "seed": 7, "num_predict": 300}}
    if model.startswith("deepseek-r1"):
        # This model ignores "think": False and spends every token reasoning. Handing it an already closed
        # thinking block makes it answer directly.
        body |= {"raw": True, "prompt": f"{system}<｜User｜>{question}<｜Assistant｜><think>\n\n</think>\n\n"}
    else:
        body |= {"system": system, "prompt": question, "think": False}
    r = client.post(f"{OLLAMA}/api/generate", json=body)
    r.raise_for_status()
    data = r.json()
    text = re.sub(r"<think>.*?</think>", "", data["response"], flags=re.DOTALL).strip()
    if "<think>" in text:  # reasoning that never ended is not an answer
        return ""
    if data.get("done_reason") == "length":  # cut off mid-sentence: keep the complete sentences only
        text = text[: max(text.rfind(c) for c in ".!?।") + 1]
    return text


def collect(data_dir: Path, models: list[str], fraction: float, client: httpx.Client | None = None, log=print) -> int:
    """Ask each sampled question in all three languages. The same model answers all three versions, so a language
    difference is never a model difference. Saved after every answer: a stopped run continues where it was."""
    client = client or httpx.Client(timeout=900)
    groups, _ = load_groups(data_dir)
    by_id = {g.id: g for g in groups}
    done = {a.id: a for a in load_answers(data_dir)}
    ids = stratified_sample(groups, fraction, seed=2026)
    # Finish one model before loading the next: swapping 5 GB models for every question is slow.
    for m, model in enumerate(models):
        for gid in ids[m::len(models)]:
            for lang in Lang:
                aid = f"{gid}-{lang.value}"
                if aid in done:
                    continue
                question = by_id[gid].questions[lang]
                text = ask(client, model, question, SYSTEM + (HINGLISH if lang is Lang.HINGLISH else ""))
                if not text:
                    log(f"{aid}: empty answer from {model}, skipped")
                    continue
                done[aid] = Answer(id=aid, group_id=gid, lang=lang.value, question=question, model=model, answer=text,
                                   collected_on=date.today().isoformat())
                save_answers(data_dir, list(done.values()))
                log(f"{len(done)}/{len(ids) * 3} {aid} [{model}] {text[:80]}")
    return len(done)
