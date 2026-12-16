"""The "why" for each verdict, in the claim's own language.

Explanations are templates filled with a sentence quoted from the evidence, never free text from a language
model, so an explanation can't invent anything. The quote always comes with its article and link.
"""

from __future__ import annotations

import re
from typing import Callable

from .citations import MISMATCH, NOT_FOUND, OUTDATED, Citation
from .claims import split_sentences
from .taxonomy import INVENTED_ENTITY
from .verify import CONTRADICTED, NEI, SUPPORTED, quantities

MAX_QUOTE = 300  # Rule 7: short snippets only

TEXT = {
    "en": {
        SUPPORTED: "Wikipedia's article “{title}” backs this up: “{quote}”",
        CONTRADICTED: "Wikipedia's article “{title}” says otherwise: “{quote}”",
        NEI: "We found no clear evidence for or against this. The closest was “{title}”.",
        "none": "We found no evidence about this, so we can't say whether it is true.",
        "conflict": "Our sources disagree about this, so we can't say. One of them is “{title}”.",
        INVENTED_ENTITY: "We could not find “{name}” anywhere on Wikipedia. It may not exist, or our sources may "
                         "not cover it.",
        "health": "This is about health. Please check it with a doctor.",
        "legal": "This is about the law. Please check it with a lawyer or the official text.",
        "financial": "This is about money. Please check it with the official source or an adviser.",
    },
    "hi": {
        SUPPORTED: "विकिपीडिया का लेख “{title}” इसकी पुष्टि करता है: “{quote}”",
        CONTRADICTED: "विकिपीडिया का लेख “{title}” कुछ और बताता है: “{quote}”",
        NEI: "हमें इसके पक्ष या विपक्ष में कोई साफ़ सबूत नहीं मिला। सबसे नज़दीकी लेख “{title}” था।",
        "none": "हमें इसके बारे में कोई सबूत नहीं मिला, इसलिए हम नहीं कह सकते कि यह सही है या नहीं।",
        "conflict": "इस पर हमारे स्रोत एकमत नहीं हैं, इसलिए हम पक्का नहीं कह सकते। उनमें से एक “{title}” है।",
        INVENTED_ENTITY: "हमें “{name}” विकिपीडिया पर कहीं नहीं मिला। हो सकता है यह मौजूद ही न हो, या हमारे स्रोतों में न हो।",
        "health": "यह स्वास्थ्य से जुड़ी बात है। कृपया डॉक्टर से पूछें।",
        "legal": "यह क़ानून से जुड़ी बात है। कृपया वकील या आधिकारिक पाठ से जाँच लें।",
        "financial": "यह पैसों से जुड़ी बात है। कृपया आधिकारिक स्रोत या सलाहकार से जाँच लें।",
    },
    "hinglish": {
        SUPPORTED: "Wikipedia ka article “{title}” isse sahi batata hai: “{quote}”",
        CONTRADICTED: "Wikipedia ka article “{title}” kuch aur kehta hai: “{quote}”",
        NEI: "Iske sahi ya galat hone ka koi saaf saboot nahi mila. Sabse kareeb article “{title}” tha.",
        "none": "Iske baare mein koi saboot nahi mila, isliye hum nahi keh sakte ki yeh sahi hai ya nahi.",
        "conflict": "Is par hamare sources alag-alag baat kehte hain, isliye pakka nahi keh sakte. Unme se ek “{title}” hai.",
        INVENTED_ENTITY: "“{name}” humein Wikipedia par kahin nahi mila. Ho sakta hai yeh exist hi na karta ho, ya "
                         "hamare sources mein na ho.",
        "health": "Yeh health se judi baat hai. Please doctor se check karein.",
        "legal": "Yeh kanoon se judi baat hai. Please lawyer ya official text se check karein.",
        "financial": "Yeh paison se judi baat hai. Please official source ya advisor se check karein.",
    },
}

_DOMAINS = {
    "health": r"health|disease|cure[sd]?|treat(?:ment|s|ed)?|medicine|vaccine|dose|symptom|cancer|diabetes|dengue|malaria|"
              r"covid|fever|doctor|ilaaj|ilaj|dawai|dawa|bimari|bukhar|इलाज|दवा|दवाई|बीमारी|रोग|टीका|टीके|बुखार|कैंसर|डेंगू|मलेरिया",
    "legal": r"section \d+|ipc|bns|bnss|crpc|law|illegal|punish(?:ed|ment|able)|bail|court|constitution|article \d+|"
             r"kanoon|dhara|saza|zamanat|samvidhan|क़ानून|कानून|धारा|सज़ा|सजा|ज़मानत|जमानत|अदालत|संविधान|अनुच्छेद",
    "financial": r"invest(?:ment)?|interest rate|loan|tax|insurance|premium|pension|returns?|stock|mutual fund|"
                 r"karz|byaj|nivesh|bima|निवेश|ब्याज|क़र्ज़|कर्ज|बीमा|पेंशन|लोन|ऋण",
}
_DOMAIN_RE = {k: re.compile(rf"(?<![\w\u0900-\u097F])(?:{v})(?![\w\u0900-\u097F])", re.IGNORECASE) for k, v in _DOMAINS.items()}


def sensitive_domain(text: str) -> str | None:
    """Health, legal or financial claims always carry a "check with an expert" note (Rule 4)."""
    return next((d for d, rx in _DOMAIN_RE.items() if rx.search(text)), None)


def default_ranker(claim: str, sentences: list[str]) -> list[float]:
    from .retrieve import reranker

    return [float(s) for s in reranker().predict([(claim, s) for s in sentences])]


def key_sentence(claim: str, passage: str, rank: Callable[[str, list[str]], list[float]] = default_ranker) -> str:
    """The sentence of the passage that speaks most directly to the claim, quoted word for word.

    For a claim with a number or date, a sentence that counts the same thing comes first: a "wrong date"
    verdict should show the right date."""
    sentences = [s.text for s in split_sentences(passage) if len(s.text.split()) >= 4]
    units = set(quantities(claim))
    sentences = [s for s in sentences if units & set(quantities(s))] or sentences
    if not sentences:
        best = passage.strip()
    elif len(sentences) == 1:
        best = sentences[0]
    else:
        scores = rank(claim, sentences)
        best = sentences[max(range(len(sentences)), key=lambda i: scores[i])]
    return best if len(best) <= MAX_QUOTE else best[: MAX_QUOTE - 1].rsplit(" ", 1)[0] + "…"


def explain(claim: str, lang: str, verdict: dict, citations: list[Citation] | None = None,
            unknown_name: str | None = None, rank=default_ranker) -> dict:
    """{"text": why, "quote": sentence or None, "citation_notes": [...], "expert_note": str or None}."""
    t = TEXT.get(lang, TEXT["en"])
    ev, label, quote = verdict["evidence"], verdict["label"], None
    if label == CONTRADICTED and ev is None:  # decided by the law tables, not by an article
        text = verdict["reason"]
    elif label in (SUPPORTED, CONTRADICTED):
        quote = key_sentence(claim, ev["text"], rank)
        text = t[label].format(title=ev["title"], quote=quote)
    elif unknown_name:
        text = t[INVENTED_ENTITY].format(name=unknown_name)
    elif ev is None:
        text = t["none"]
    else:
        text = t["conflict" if "disagrees" in verdict["reason"] else NEI].format(title=ev["title"])
    domain = sensitive_domain(claim)
    return {
        "text": text,
        "quote": quote,
        "citation_notes": [f"{c.text}: {c.detail}" for c in citations or [] if c.status in (NOT_FOUND, OUTDATED, MISMATCH) and c.detail != text],
        "expert_note": t[domain] if domain else None,
    }
