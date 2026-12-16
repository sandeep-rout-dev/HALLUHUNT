"""Facts about Indian codes that the citation checker relies on.

Sources
- IPC -> BNS: "Correspondence Table and Comparison Summary of the BNS to the IPC", Central Academy for Police
  Training, Bhopal (published on keralaprisons.gov.in).
- CrPC -> BNSS: cross-checked between Delhi Police training notices and the Manupatra renumbering sheet.
- Section counts and dates: the Wikipedia articles on each code; CrPC's 484 from a Delhi Police training notice.

Only sections confirmed in those sources are listed. A missing section means "we don't know the new number".
"""

from __future__ import annotations

from dataclasses import dataclass

REPLACED_ON = "1 July 2024"


@dataclass(frozen=True)
class Code:
    short: str
    name: str
    sections: int
    replaced_by: str | None = None


CODES: dict[str, Code] = {
    "IPC": Code("IPC", "Indian Penal Code", 511, "BNS"),
    "CRPC": Code("CrPC", "Code of Criminal Procedure", 484, "BNSS"),
    "IEA": Code("Evidence Act", "Indian Evidence Act", 167, "BSA"),
    "BNS": Code("BNS", "Bharatiya Nyaya Sanhita", 358),
    "BNSS": Code("BNSS", "Bharatiya Nagarik Suraksha Sanhita", 531),
    "BSA": Code("BSA", "Bharatiya Sakshya Adhiniyam", 170),
}
LAST_ARTICLE = 395  # later additions are lettered (21A, 51A, 371J); the numbering never passes 395

# old section -> (new section, subject)
NEW_SECTION: dict[str, dict[str, tuple[str, str]]] = {
    "IPC": {
        "34": ("3(5)", "common intention"), "120B": ("61(2)", "criminal conspiracy"),
        "295A": ("299", "outraging religious feelings"), "302": ("103(1)", "punishment for murder"),
        "304": ("105", "culpable homicide not amounting to murder"), "304A": ("106(1)", "causing death by negligence"),
        "304B": ("80", "dowry death"), "306": ("108", "abetment of suicide"), "307": ("109", "attempt to murder"),
        "323": ("115(2)", "voluntarily causing hurt"), "324": ("118(1)", "causing hurt by dangerous weapons"),
        "354": ("74", "assault on a woman"), "354D": ("78", "stalking"), "376": ("64", "punishment for rape"),
        "379": ("303(2)", "punishment for theft"), "392": ("309(4)", "punishment for robbery"),
        "395": ("310(2)", "punishment for dacoity"), "406": ("316(2)", "criminal breach of trust"),
        "420": ("318(4)", "cheating"), "468": ("336(3)", "forgery for cheating"),
        "498A": ("85", "cruelty by husband or relatives"), "499": ("356(1)", "defamation"),
        "500": ("356(2)", "punishment for defamation"), "504": ("352", "intentional insult"),
        "506": ("351(2)", "criminal intimidation"), "509": ("79", "insulting the modesty of a woman"),
    },
    "CRPC": {
        "125": ("144", "maintenance of wives, children and parents"), "144": ("163", "urgent prohibitory orders"),
        "154": ("173", "first information report (FIR)"), "161": ("180", "police examination of witnesses"),
        "438": ("482", "anticipatory bail"), "482": ("528", "inherent powers of the High Court"),
    },
    "IEA": {},
}

# The classic half-update: the new code's name with the old code's number. BNS 302 is about hurting religious
# feelings, not murder. (new code, number) -> (words that show the old subject is meant, correct section)
OLD_NUMBER_IN_NEW_CODE: dict[tuple[str, str], tuple[str, str]] = {
    ("BNS", "302"): (r"murder|hatya|qatl|हत्या|क़त्ल|कत्ल", "103(1)"),
    ("BNS", "306"): (r"suicide|aatmahatya|atmahatya|आत्महत्या", "108"),
    ("BNS", "307"): (r"attempt(?:ed)? (?:to )?murder|hatya ke? prayas|हत्या के प्रयास|हत्या का प्रयास", "109"),
    ("BNSS", "438"): (r"anticipatory|agrim zamanat|अग्रिम ज़मानत|अग्रिम जमानत", "482"),
    ("BNSS", "154"): (r"\bFIR\b|first information|एफआईआर|प्राथमिकी", "173"),
    ("BNSS", "125"): (r"maintenance|alimony|guzara|bharan|गुज़ारा|भरण", "144"),
}
