"""What kind of mistake is it? Six types, decided by rules so every label can be explained.

wrong_date         a year or date that disagrees with the evidence
wrong_number       any other number that disagrees, including the wrong section of a law
wrong_attribution  the fact is linked to the wrong person, place or thing
outdated_fact      it used to be true (renamed city, replaced law)
fake_citation      a link, paper or legal section that does not exist
invented_entity    a name we could not find anywhere; reported as "possibly", since a gap in our sources
                   looks the same
"""

from __future__ import annotations

import re

from .citations import MISMATCH, NOT_FOUND, OUTDATED, Citation
from .retrieve import content_words, mentions
from .verify import CONTRADICTED, NEI, clashing_numbers, numbers

WRONG_DATE, WRONG_NUMBER, WRONG_ATTRIBUTION = "wrong_date", "wrong_number", "wrong_attribution"
OUTDATED_FACT, FAKE_CITATION, INVENTED_ENTITY, OTHER = "outdated_fact", "fake_citation", "invented_entity", "other"

_MONTHS = {
    m: i for i, names in enumerate((
        "january jan janvari जनवरी", "february feb farvari फरवरी फ़रवरी", "march mar मार्च", "april apr अप्रैल",
        "may मई", "june jun जून", "july jul julai जुलाई", "august aug agast अगस्त", "september sep sept sitambar सितंबर सितम्बर",
        "october oct aktubar अक्टूबर", "november nov navambar नवंबर नवम्बर", "december dec disambar दिसंबर दिसम्बर"), 1)
    for m in names.split()
}
_M = "|".join(sorted(_MONTHS, key=len, reverse=True))
_DAY_MONTH = re.compile(rf"\b(\d{{1,2}})(?:st|nd|rd|th)?\s+({_M})(?![\w\u0900-\u097F])"
                        rf"|(?<![\w\u0900-\u097F])({_M})\s+(\d{{1,2}})(?!\d)", re.IGNORECASE)
_RENAMED = re.compile(r"renamed|formerly|previously (?:known|called)|erstwhile|old name|नाम बदल|पूर्व नाम|पुराना नाम",
                      re.IGNORECASE)


def day_months(text: str) -> set[tuple[int, int]]:
    out = set()
    for d1, m1, m2, d2 in _DAY_MONTH.findall(text):
        out.add((int(d1 or d2), _MONTHS[(m1 or m2).lower()]))
    return out


def _was_renamed(claim: str, evidence: str) -> bool:
    """The evidence says something in the claim is an old name, e.g. "Sri Vijaya Puram, formerly Port Blair"."""
    for m in _RENAMED.finditer(evidence):
        near = evidence[max(0, m.start() - 60): m.end() + 60]
        if any(w in near for w in content_words(claim) if w[0].isupper() or not w.isascii()):
            return True
    return False


def citation_type(citations: list[Citation]) -> str | None:
    statuses = {c.status for c in citations}
    if NOT_FOUND in statuses:
        return FAKE_CITATION
    if MISMATCH in statuses:
        return WRONG_NUMBER
    return OUTDATED_FACT if OUTDATED in statuses else None


def classify(claim: str, label: str, evidence: str = "", citations: list[Citation] | None = None,
             unknown_name: str | None = None) -> str | None:
    """The mistake type, or None when there is nothing wrong to name."""
    from_citation = citation_type(citations or [])
    if from_citation:
        return from_citation
    if label == NEI:
        return INVENTED_ENTITY if unknown_name else None
    if label != CONTRADICTED:
        return None
    if _was_renamed(claim, evidence):
        return OUTDATED_FACT
    clash = clashing_numbers(claim, evidence)
    if clash and clash[0] == "(year date)":
        return WRONG_DATE
    c_days, e_days = day_months(claim), day_months(evidence)
    if c_days and e_days and not c_days & e_days:
        return WRONG_DATE
    if clash:
        return WRONG_NUMBER
    # Names can only be compared within one script: "Akbar" is never found in a Hindi passage.
    hindi = bool(re.search(r"[\u0900-\u097F]", evidence))
    names = [w for w in content_words(claim) if (not w.isascii() if hindi else w[0].isupper())]
    missing = [w for w in names if not mentions(evidence, (w,))]
    if missing:
        return WRONG_ATTRIBUTION
    if numbers(claim) - numbers(evidence) and numbers(evidence):
        return WRONG_NUMBER
    return OTHER
