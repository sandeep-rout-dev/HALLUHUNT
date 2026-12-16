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
4. Pronoun resolution. "It was launched in 2015" → "<topic> was launched in
   2015", where the topic is the main entity of the first sentence. The
   original text and its character span are kept for highlighting.

Every claim keeps its exact (start, end) span in the original answer, so the
UI can underline it.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .lang import detect

# ----------------------------------------------------------------- sentences

_ABBREV = [
    "Dr", "Mr", "Mrs", "Ms", "Prof", "Sr", "Jr", "St", "Mt", "No", "Nos", "Rs", "Re", "Govt", "Dept", "Art", "Sec",
    "vs", "etc", "abbr", "lit", "e.g", "i.e", "approx", "Jan", "Feb", "Mar", "Apr", "Jun", "Jul", "Aug", "Sep", "Sept", "Oct",
    "Nov", "Dec", "U.S", "U.K", "Ltd", "Co", "Inc", "Fig", "Vol", "pp", "ca", "c",
]
_ABBREV_RE = re.compile(r"\b(?:" + "|".join(re.escape(a) for a in _ABBREV) + r")\.$", re.IGNORECASE)
_INITIAL_RE = re.compile(r"(?:^|\s)[A-Z]\.$")  # "B." in "B. R. Ambedkar"
_BULLET = re.compile(r"^\s*(?:[-*•▪◦]|\d{1,2}[.)]|[a-z][.)])\s+")
_END = re.compile(r"[.!?।](?=[\"'”’)\]]*(?:\s|$))")


@dataclass
class Span:
    text: str
    start: int
    end: int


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
    r"|\s+(?:और|लेकिन|किंतु|परंतु|जबकि|तथा)\s+|,?\s+(?:aur|lekin|par|magar|jabki)\s+",
    re.IGNORECASE,
)
_VERBISH = re.compile(
    r"\b(?:is|are|was|were|has|have|had|will|can|did|does|became|won|launched|founded|built|introduced|"
    r"started|began|gives|provides|covers|lies|flows|passes|joined|declared|replaced|ended|named|"
    r"\w+ed)\b"
    r"|(?:है|हैं|था|थी|थे|हुआ|हुई|हुए|गया|गई|गए|रहा|रही|देता|देती|मिलता|मिलती|बना|बनी|किया|की)(?=\s|$|[।,.])"
    r"|\b(?:hai|hain|tha|thi|the|hua|hui|gaya|gayi|milta|milti|deta|deti|bana|bani|kiya|jeeta|jeeti)\b",
    re.IGNORECASE,
)


def split_clauses(sentence: Span) -> list[Span]:
    pieces: list[Span] = []
    pos = 0
    for m in _CLAUSE_JOINERS.finditer(sentence.text):
        left = sentence.text[pos:m.start()]
        right = sentence.text[m.end():]
        if _looks_like_statement(left) and _looks_like_statement(right):
            _push(pieces, sentence, pos, m.start())
            pos = m.end()
    _push(pieces, sentence, pos, len(sentence.text))
    return pieces


def _looks_like_statement(s: str) -> bool:
    words = s.split()
    return len(words) >= 3 and bool(_VERBISH.search(s))


def _push(out: list[Span], sent: Span, a: int, b: int) -> None:
    raw = sent.text[a:b]
    lead = len(raw) - len(raw.lstrip())
    txt = raw.strip().rstrip(",;")
    if txt:
        start = sent.start + a + lead
        out.append(Span(txt, start, start + len(txt)))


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
_COPULA = re.compile(r"\b(?:is|are|was|were|hai|hain|tha|thi|the)\b|(?:है|हैं|था|थी|थे)(?=\s|$|[।,.])", re.IGNORECASE)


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
    if sig["number"] or sig["entity"] or sig["copula"]:
        return True, ", ".join(k for k, v in sig.items() if v)
    return False, "no factual signal"


# -------------------------------------------------------- pronoun resolution

_PRONOUN_START = re.compile(
    r"^(?:It|This|He|She|They|The scheme|The act|The law|The temple|The river|The state|"
    r"यह|वह|ये|वो|इसे|इसका|इसकी|इसके|उसका|उसकी|उसके|"
    r"Ye|Yeh|Woh|Wo|Isse|Iska|Iski|Iske|Uska|Uski|Uske)\b",
    re.IGNORECASE,  # clauses split from the middle of a sentence start lower-case ("it covers ...")
)
_ENTITY_SPAN = re.compile(r"(?:[A-Z][\w\-]*(?:\s+(?:of|the|and|de|ka|ki|ke)\s+|\s+)?)+[A-Z0-9][\w\-]*|[A-Z][\w\-]{2,}")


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


def extract_claims(answer: str, include_uncheckable: bool = False) -> list[Claim]:
    claims: list[Claim] = []
    topic: str | None = None
    for sent in split_sentences(answer):
        # The topic comes from the first sentence that names something, never from a pronoun sentence.
        if topic is None and not _PRONOUN_START.match(sent.text):
            topic = topic_of(sent.text)
        for clause in split_clauses(sent):
            ok, reason = is_checkable(clause.text)
            if not ok and not include_uncheckable:
                continue
            resolved = clause.text
            if topic and _PRONOUN_START.match(clause.text) and detect(clause.text).lang != "hi":
                resolved = _PRONOUN_START.sub(topic, clause.text, count=1)
            claims.append(Claim(
                id=len(claims) + 1, text=resolved, original=clause.text, start=clause.start, end=clause.end,
                lang=detect(clause.text).lang, checkable=ok, reason=reason, signals=fact_signals(clause.text),
            ))
    return claims
