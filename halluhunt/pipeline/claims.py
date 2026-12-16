"""Split an answer into atomic, checkable claims, without an LLM.

Steps:
1. Sentence split. Handles . ? ! and the Devanagari danda (।), new lines,
   bullets and numbered lists, and protects abbreviations ("Dr.", "B. R.",
   "Rs.", "i.e."), decimals and initials.
2. Clause split. Splits on ";" and on clause-joining words ("and", "but",
   "whereas", "और", "लेकिन", "aur", "lekin"), but only when *both* halves
   still look like a full statement. Joined noun lists ("Gujarat and Rajasthan")
   are left alone.
3. Checkability filter. Drops greetings, hedges, questions and advice. Keeps
   sentences with a fact signal: a number, a date, a named entity or a
   copula ("is / was / है / tha").
4. Subject resolution. "It was launched in 2015" → "<topic> was launched in
   2015", "यह बाँध ..." → "हीराकुंड बाँध ...". The topic is what the first
   sentence is about: a Wikipedia title if the caller passes `find_subject`,
   otherwise a guess from capital letters (Roman script only). A clause cut
   off from its subject ("... and was built by X") gets it back.

Every claim keeps its exact (start, end) span in the original answer, so the
UI can underline it.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Callable

from .lang import detect

# ----------------------------------------------------------------- sentences

_ABBREV = [
    "Dr", "Mr", "Mrs", "Ms", "Prof", "Sr", "Jr", "St", "Mt", "No", "Nos", "Rs", "Re", "Govt", "Dept", "Art", "Sec",
    "vs", "etc", "abbr", "lit", "e.g", "i.e", "approx", "Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep", "Sept", "Oct",
    "Nov", "Dec", "U.S", "U.K", "Ltd", "Co", "Inc", "Fig", "Vol", "pp", "ca", "c",
]
_ABBREV_RE = re.compile(r"\b(?:" + "|".join(re.escape(a) for a in _ABBREV) + r")\.$", re.IGNORECASE)
_INITIAL_RE = re.compile(  # "B." in "B. R. Ambedkar", "एल." in "एल. के. झा"
    r"(?:^|\s)(?:(?:[A-Z]\.)*[A-Z]|ए|बी|सी|डी|ई|एफ|जी|एच|आई|जे|के|एल|एम|एन|ओ|पी|क्यू|आर|एस|टी|यू|वी|डॉ|श्री|मो)\.$")
_BULLET = re.compile(r"^\s*(?:[-*•▪◦]|\d{1,2}[.)]|[a-z][.)])\s+")
_END = re.compile(r"[.!?।](?=[\"'”’)\]]*(?:\s|$))")


@dataclass
class Span:
    text: str
    start: int
    end: int
    subject: str | None = None  # set on a clause that was cut off from its subject


def split_sentences(text: str) -> list[Span]:
    spans: list[Span] = []
    for line_match in re.finditer(r"[^\n]+", text):
        line, base = line_match.group(), line_match.start()
        bullet = _BULLET.match(line)
        offset = bullet.end() if bullet else 0
        start = offset
        for m in _END.finditer(line, offset):
            end = m.end()
            piece = line[start:end]
            stripped = piece.rstrip()
            if stripped.endswith(".") and (_ABBREV_RE.search(stripped) or _INITIAL_RE.search(stripped)):
                continue  # "Dr." or "B." is not a sentence end
            if re.search(r"\d\.$", stripped) and re.match(r"\d", line[end:end + 1] or ""):
                continue  # decimal number
            _add(spans, line, base, start, end)
            start = end
        _add(spans, line, base, start, len(line))
    return spans


def _add(spans: list[Span], line: str, base: int, start: int, end: int) -> None:
    piece = line[start:end]
    lead = len(piece) - len(piece.lstrip())
    piece = piece.strip()
    if piece:
        s = base + start + lead
        spans.append(Span(piece, s, s + len(piece)))


# ------------------------------------------------------------------- clauses

_CLAUSE_JOINERS = re.compile(
    r"\s*;\s*|,?\s+(?:and|but|whereas|while|although|however,)\s+(?=\S)"
    r"|\s+(?:और|लेकिन|किंतु|परंतु|जबकि|तथा)\s+|,?\s+(?:aur|lekin|magar|jabki)\s+",
    re.IGNORECASE,
)
_VERB_EN = (r"(?:is|are|was|were|has|have|had|will|can|did|does|became|won|founded|built|began|gives|provides|covers|"
            r"lies|flows|passes|offers|includes|aims|allows|protects|represents|marks|houses|(?-i:[a-z]{3,}ed))\b")
_VERB_HI = (r"(?<![\u0900-\u097F])(?:है|हैं|था|थी|थे|हुआ|हुई|हुए|गया|गई|गयी|गए|रहा|रही|देता|देती|मिलता|मिलती|मिलते|बना|बनी|किया)"
            r"(?![\u0900-\u0963])")
_VERB_HINGLISH = r"\b(?:hai|hain|tha|thi|the|hua|hui|gaya|gayi|milta|milti|milte|deta|deti|bana|bani|kiya|jeeta|jeeti)\b"
# "the" is a verb in Hinglish (थे) and an article in English, so the language decides which list applies.
_VERBS = {
    "en": re.compile(rf"\b{_VERB_EN}", re.IGNORECASE),
    "hi": re.compile(_VERB_HI),
    "hinglish": re.compile(rf"{_VERB_HINGLISH}|{_VERB_HI}", re.IGNORECASE),
}
_STARTS_WITH_VERB = re.compile(rf"^(?:(?:also|then|later|soon|now|[a-z]+ly)\s+)*{_VERB_EN}", re.IGNORECASE)


def split_clauses(sentence: Span) -> list[Span]:
    lang = detect(sentence.text).lang
    pieces: list[Span] = []
    pos, subject = 0, None
    for m in _CLAUSE_JOINERS.finditer(sentence.text):
        left = sentence.text[pos:m.start()]
        right = sentence.text[m.end():]
        if not (_looks_like_statement(left, lang) and _looks_like_statement(right, lang)):
            continue
        next_subject = None
        if lang == "en" and _STARTS_WITH_VERB.match(right):
            next_subject = subject or _subject_before_verb(left)
            if not next_subject:
                continue  # better one long claim than one that doesn't say what it is about
        _push(pieces, sentence, pos, m.start(), subject)
        pos, subject = m.end(), next_subject
    _push(pieces, sentence, pos, len(sentence.text), subject)
    return pieces


def _looks_like_statement(s: str, lang: str) -> bool:
    return len(s.split()) >= 3 and bool(_VERBS[lang].search(s))


def _subject_before_verb(clause: str) -> str | None:
    """"The scheme was launched in 2015" -> "The scheme"."""
    m = _VERBS["en"].search(clause)
    words = clause[: m.start()].strip(" ,").split() if m else []
    return " ".join(words) if 1 <= len(words) <= 10 else None


def _push(out: list[Span], sent: Span, a: int, b: int, subject: str | None = None) -> None:
    raw = sent.text[a:b]
    lead = len(raw) - len(raw.lstrip())
    txt = raw.strip().rstrip(",;")
    if txt:
        start = sent.start + a + lead
        out.append(Span(txt, start, start + len(txt), subject))


# -------------------------------------------------------------- checkability

_NOT_A_CLAIM = re.compile(
    r"^(?:sure|certainly|of course|great question|hope this helps|i hope|let me know|feel free|note:|"
    r"in summary|in conclusion|here (?:is|are)|i think|i believe|i'm not sure|as an ai|please consult|"
    r"consult a|you should|you can|you may|it is advisable|always)\b"
    r"|^(?:ummid|umeed|zaroor|bilkul|dhanyavaad|shukriya)\b"
    r"|^(?:मुझे लगता|आशा है|कृपया|धन्यवाद|ज़रूर|बिल्कुल)",
    re.IGNORECASE,
)
_NUMBER = re.compile(r"\d|₹|lakh|crore|लाख|करोड़|hazaar|हज़ार")
_YEARISH = re.compile(r"\b(1[0-9]{3}|20[0-9]{2})\b")
_CAPITALISED = re.compile(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-zA-Z\-]+")
_COPULA = re.compile(r"\b(?:is|are|was|were|hai|hain|tha|thi)\b|(?:है|हैं|था|थी|थे)(?=\s|$|[।,.])", re.IGNORECASE)


def fact_signals(text: str) -> dict:
    return {
        "number": bool(_NUMBER.search(text)),
        "year": bool(_YEARISH.search(text)),
        "entity": bool(_CAPITALISED.search(text)),
        "copula": bool(_COPULA.search(text)),
    }


_REFERENCE = re.compile(r"https?://\S+|\b10\.\d{4,9}/\S+", re.IGNORECASE)


def is_checkable(text: str) -> tuple[bool, str]:
    t = _REFERENCE.sub("", text).strip()  # links are checked on their own: "See https://..." is not a claim
    if len(t.split()) < 3:
        return False, "too short"
    if t.endswith("?"):
        return False, "question"
    if _NOT_A_CLAIM.search(t):
        return False, "filler, hedge or advice"
    sig = fact_signals(t)
    if sig["number"] or sig["entity"] or sig["copula"] or _VERBS["hi"].search(t):
        return True, ", ".join(k for k, v in sig.items() if v)
    return False, "no factual signal"


# -------------------------------------------------------- subject resolution

# "The scheme", "यह बाँध", "is yojana": a general noun standing in for the name.
_GENERIC = {
    "en": "scheme act law code temple river state village city initiative programme program mission movement dam lake "
          "battle war building monument project festival tournament university institute exam policy",
    "hi": "योजना झील राज्य शहर गाँव गांव बाँध बांध आंदोलन आन्दोलन मंदिर कार्यक्रम नदी मिशन पहल संस्थान स्मारक किला युद्ध "
          "लड़ाई अधिनियम कानून क़ानून टूर्नामेंट परीक्षा नीति",
    "hinglish": "yojana scheme jheel lake rajya state sheher city gaon village bandh dam andolan movement mandir "
                "temple nadi river mission yudh ladai kanoon act exam",
}
_G = {k: "|".join(v.split()) for k, v in _GENERIC.items()}
_END_HI = r"(?![\u0900-\u0963])"
# Nouns after "यह" that do not stand for the topic: "यह आंकड़ा" is about the figure, not the country.
_OTHER_NOUN = r"(?!\s+(?:आंकड़ा|आँकड़ा|मापन|बात|घटना|जानकारी|परिवर्तन|संख्या|नाम|तारीख|दिन|निर्णय|लक्ष्य))"
# Left out on purpose: he, she, they, वे ("He commissioned the temple" is not about the temple) and a bare "this"
# before most verbs ("This makes Gujarat ..." is about the whole previous sentence).
_REFERENCES: list[tuple[re.Pattern, str]] = [(re.compile(p, re.IGNORECASE), t) for p, t in (
    (rf"^(?:the|this)\s+(?:{_G['en']})\b", "{X}"),
    (r"^it\b(?!\s+(?:is|was)\s+(?:the first time|[a-z]+ that))", "{X}"),
    (r"^this(?=\s+(?:is|was)\s+(?:an?|the)\b)", "{X}"),
    (r"^its\b", "{X}'s"),
    (rf"^(?:यह|वह|इस|उस)\s+(?:{_G['hi']}){_END_HI}", "{X}"),
    (rf"^(?:यह|वह|ये){_END_HI}{_OTHER_NOUN}", "{X}"),
    (rf"^[इउ]सके\s+(?:अलावा|अतिरिक्त){_END_HI}", ""),  # "besides this": nothing to fill in
    (rf"^[इउ]सका{_END_HI}", "{X} का"), (rf"^[इउ]सकी{_END_HI}", "{X} की"), (rf"^[इउ]सके{_END_HI}", "{X} के"),
    (rf"^[इउ]से{_END_HI}", "{X} को"), (rf"^[इउ]समें{_END_HI}", "{X} में"), (rf"^[इउ]सने{_END_HI}", "{X} ने"),
    (rf"^(?:ye|yeh|woh|wo|is|us)\s+(?:{_G['hinglish']})\b", "{X}"),
    (r"^(?:ye|yeh|woh|wo)\b", "{X}"),
    (r"^(?:iska|uska)\b", "{X} ka"), (r"^(?:iski|uski)\b", "{X} ki"), (r"^(?:iske|uske)\b", "{X} ke"),
    (r"^(?:isme|ismein|usme|usmein)\b", "{X} mein"), (r"^(?:ise|use|isko|usko)\b", "{X} ko"),
    (r"^(?:isne|usne)\b", "{X} ne"),
)]


def refers_back(text: str) -> bool:
    return any(p.match(text) for p, _ in _REFERENCES)


def resolve(text: str, topic: str | None, introduced_in: str = "") -> str:
    """Put the topic in place of an opening "it", "this scheme", "यह", "इसका", "iska".

    Only when it is safe, because a wrong name turns a true sentence into a false claim:
    - "the tournament" is replaced only if the topic or the sentence that introduced it used that word;
    - never with two names ("Bhubaneswar and Rourkela"), or when the sentence already has the name."""
    if not topic or topic in text or re.search(r"\s(?:and|और|aur)\s", topic):
        return text
    for pattern, template in _REFERENCES:
        m = pattern.match(text)
        if not m:
            continue
        noun = m.group().split()[-1] if " " in m.group().strip() else None
        if not template or (noun and noun.lower() not in f"{topic} {introduced_in}".lower()):
            return text
        rest, last = text[m.end():], topic.split()[-1]
        if re.match(rf"\s+{re.escape(last)}(?![\w\u0900-\u097F])", rest):  # "यह संशोधन" + "संविधान संशोधन"
            rest = rest.lstrip()[len(last):]
        return template.format(X=topic) + rest
    return text


_ENTITY_SPAN = re.compile(r"(?:[A-Z][\w\-]*(?:\s+(?:of|the|and|de|ka|ki|ke)\s+|\s+)?)+[A-Z0-9][\w\-]*|[A-Z][\w\-]{2,}")
_OPENING_NAME = re.compile(
    r"^(?:(?:The|A|An)\s+)?([A-Z][\w\-]*(?:\s+(?:(?:of|the|and|in|for|to)\s+)*[A-Z0-9][\w\-]*)*)(?!['’]s)(?![\w\-])")
_MONTH = re.compile(r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\b")


def subject_guess(sentence: str) -> str | None:
    """What a Roman-script sentence is about, from capital letters alone.

    Its opening name if it starts with one ("Make in India was ..."). Otherwise the longest name in it, which
    is right for "The first IIT was IIT Kharagpur". Dates are never the subject."""
    m = _OPENING_NAME.match(sentence)
    if m and not _MONTH.search(m.group(1)) and m.group(1) not in {"In", "On", "At", "It", "This", "He", "She", "They", "The"}:
        return m.group(1)
    return topic_of(_MONTH.sub(" ", sentence))


def topic_of(sentence: str) -> str | None:
    """The main entity of a sentence: its longest capitalised span (Roman script only)."""
    lead = re.compile(r"^(?:The|A|An|In|On|At|It|This|He|She|They)\s+")
    candidates = []
    for m in _ENTITY_SPAN.finditer(sentence):
        c = lead.sub("", m.group().strip())
        if c and c[0].isupper() and c not in {"It", "This", "He", "She", "They", "The"}:
            candidates.append(c)
    return max(candidates, key=len) if candidates else None


# ------------------------------------------------------------------- claims

@dataclass
class Claim:
    id: int
    text: str  # what we verify (pronouns resolved)
    original: str  # exactly as written in the answer
    start: int
    end: int
    lang: str
    checkable: bool
    reason: str
    signals: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def extract_claims(answer: str, include_uncheckable: bool = False,
                   find_subject: Callable[[str], str | None] | None = None) -> list[Claim]:
    claims: list[Claim] = []
    topic: str | None = None
    introduced_in = ""
    for sent in split_sentences(answer):
        # The topic comes from the first sentence that names something, never from a pronoun sentence.
        if topic is None and not refers_back(sent.text):
            topic = find_subject(sent.text) if find_subject else None
            # Hinglish puts names side by side ("Taj Mahal Shah Jahan ne ..."), so capitals alone mislead there.
            if topic is None and not (find_subject and detect(sent.text).lang == "hinglish"):
                topic = subject_guess(sent.text)
            introduced_in = sent.text if topic else ""
        for clause in split_clauses(sent):
            ok, reason = is_checkable(clause.text)
            if not ok and not include_uncheckable:
                continue
            resolved = resolve(f"{clause.subject} {clause.text}" if clause.subject else clause.text, topic, introduced_in)
            claims.append(Claim(
                id=len(claims) + 1, text=resolved, original=clause.text, start=clause.start, end=clause.end,
                lang=detect(clause.text).lang, checkable=ok, reason=reason, signals=fact_signals(clause.text),
            ))
    return claims
