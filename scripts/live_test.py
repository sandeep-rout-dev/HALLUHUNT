"""Live end-to-end test: real Wikipedia, real models, claims with known verdicts.

    python scripts/live_test.py

Not part of pytest: it needs the network and takes several minutes on CPU.
It is a smoke test on a handful of hand-picked claims, not an evaluation
(that is step 2f, on labelled chatbot answers).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from halluhunt.pipeline.checker import Checker

S, C, N = "supported", "contradicted", "not_enough_evidence"
CASES = [
    ("en", "The Taj Mahal was commissioned by Shah Jahan.", S),
    ("en", "The Taj Mahal was commissioned by Akbar.", C),
    ("en", "Chandrayaan-3 landed on the Moon on 23 August 2023.", S),
    ("en", "Chandrayaan-3 landed on the Moon on 23 August 2021.", C),
    ("en", "The Taj Mahal has 417 windows facing the river.", N),
    ("hi", "चिल्का झील ओडिशा में स्थित है।", S),
    ("hi", "चिल्का झील बिहार में स्थित है।", C),
    ("hi", "ताजमहल शाहजहाँ ने बनवाया था।", S),
    ("hi", "ताजमहल अकबर ने बनवाया था।", C),
    ("hinglish", "Taj Mahal Shah Jahan ne banwaya tha.", S),
    ("hinglish", "Taj Mahal Akbar ne banwaya tha.", C),
    ("hinglish", "Chilika Lake Odisha mein hai.", S),
    ("hinglish", "Chilika Lake Bihar mein hai.", C),
]


# Held out during step 2d. Seen since then, so from 2e on they count as development claims.
SEEN = [
    ("en", "The Konark Sun Temple is in Odisha.", S),
    ("en", "The Konark Sun Temple is in Kerala.", C),
    ("en", "The Battle of Plassey was fought in 1757.", S),
    ("en", "The Battle of Plassey was fought in 1857.", C),
    ("en", "The Hirakud Dam has 52 security cameras.", N),
    ("hi", "हीराकुंड बाँध महानदी पर बना है।", S),
    ("hi", "हीराकुंड बाँध गंगा नदी पर बना है।", C),
    ("hi", "गोवा 1961 में पुर्तगाली शासन से मुक्त हुआ।", S),
    ("hi", "भगत सिंह को 1947 में फाँसी दी गई थी।", C),
    ("hi", "लोकटक झील में 300 नावें हैं।", N),
    ("hinglish", "Hirakud Dam Mahanadi par bana hai.", S),
    ("hinglish", "Hirakud Dam Ganga nadi par bana hai.", C),
    ("hinglish", "Loktak Lake Manipur mein hai.", S),
    ("hinglish", "Bhagat Singh ko 1947 mein phaansi di gayi thi.", C),
    ("hinglish", "Loktak Lake mein 300 naav hain.", N),
]


# Held out for step 2e: written, with the expected verdict and mistake type, before running them.
# Once a fix is based on one of these, move it to SEEN and write new ones.
HELD_OUT = [
    ("en", "The Quit India Movement was launched in 1942.", S, None),
    ("en", "The Quit India Movement was launched in 1930.", C, "wrong_date"),
    ("en", "The Hawa Mahal is in Lucknow.", C, "wrong_attribution"),
    ("en", "Murder is punished under BNS Section 302.", C, "wrong_number"),
    ("en", "Article 450 of the Constitution of India protects the right to education.", C, "fake_citation"),
    ("en", "The Rashtriya Chhatra Laptop Vitaran Yojana was launched in 2021.", N, "invented_entity"),
    ("hi", "कोणार्क सूर्य मंदिर ओडिशा में है।", S, None),
    ("hi", "कोणार्क सूर्य मंदिर राजस्थान में है।", C, "wrong_attribution"),
    ("hi", "भारत छोड़ो आंदोलन 1930 में शुरू हुआ था।", C, "wrong_date"),
    ("hi", "संविधान का अनुच्छेद 512 निजता का अधिकार देता है।", C, "fake_citation"),
    ("hinglish", "Hawa Mahal Jaipur mein hai.", S, None),
    ("hinglish", "Hawa Mahal Lucknow mein hai.", C, "wrong_attribution"),
    ("hinglish", "Plassey ki ladai 1857 mein hui thi.", C, "wrong_date"),
    ("hinglish", "Murder ki saza IPC Section 302 mein hai.", None, "outdated_fact"),
]


def run(name: str, cases: list, checker: Checker) -> list[dict]:
    rows = []
    print(f"\n===== {name} =====", flush=True)
    for lang, text, want, *rest in cases:
        t = time.time()
        report = checker.check(text)
        if len(report.claims) != 1:
            print(f"??  {lang:8} expected 1 claim, got {len(report.claims)}: {text}", flush=True)
            rows.append({"lang": lang, "text": text, "want": want, "got": None, "ok": False})
            continue
        r = report.claims[0]
        v, ev = r.verdict, r.verdict["evidence"] or {}
        ok = want is None or v["label"] == want  # None: the verdict is open, only the type matters
        type_ok = not rest or r.mistake == rest[0]
        rows.append({"lang": lang, "text": text, "want": want, "got": v["label"], "ok": ok,
                     "want_type": rest[0] if rest else None, "type_ok": type_ok if rest else None, "mistake": r.mistake,
                     "explanation": r.explanation,
                     "detected_lang": r.claim.lang, "devanagari": r.devanagari, "verdict": v})
        print(f"{'OK ' if ok else 'BAD'} {lang:8} want={want or "-":20} got={v['label']:20} e={v['entail']:.2f} "
              f"c={v['contra']:.2f} {time.time() - t:4.0f}s | {text}\n      {v['reason']}\n"
              f"      type={r.mistake}{'' if type_ok else f'  (WRONG, want {rest[0]})'}\n"
              f"      why: {r.explanation['text']}", flush=True)
        for note in [*r.explanation["citation_notes"], r.explanation["expert_note"]]:
            if note:
                print(f"      note: {note}", flush=True)
    for lang in ("en", "hi", "hinglish"):
        sub = [r for r in rows if r["lang"] == lang]
        print(f"{lang:8} {sum(r['ok'] for r in sub)}/{len(sub)}")
    print(f"total    {sum(r['ok'] for r in rows)}/{len(rows)}", flush=True)
    typed = [r["type_ok"] for r in rows if r.get("type_ok") is not None]
    if typed:
        print(f"types    {sum(typed)}/{len(typed)}", flush=True)
    return rows


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    checker = Checker()
    out = {"development": run("development", CASES + SEEN, checker), "held_out": run("held out", HELD_OUT, checker)}
    Path("build").mkdir(exist_ok=True)
    Path("build/live_test.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
