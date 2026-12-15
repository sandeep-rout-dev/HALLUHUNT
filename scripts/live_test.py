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


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    checker, rows = Checker(), []
    for lang, text, want in CASES:
        t = time.time()
        report = checker.check(text)
        if len(report.claims) != 1:
            print(f"??  {lang:8} expected 1 claim, got {len(report.claims)}: {text}", flush=True)
            rows.append({"lang": lang, "text": text, "want": want, "got": None, "ok": False})
            continue
        r = report.claims[0]
        v, ev = r.verdict, r.verdict["evidence"] or {}
        ok = v["label"] == want
        rows.append({"lang": lang, "text": text, "want": want, "got": v["label"], "ok": ok,
                     "detected_lang": r.claim.lang, "devanagari": r.devanagari, "verdict": v})
        print(f"{'OK ' if ok else 'BAD'} {lang:8} want={want:20} got={v['label']:20} e={v['entail']:.2f} "
              f"c={v['contra']:.2f} {time.time() - t:4.0f}s | {text}\n      {v['reason']}\n"
              f"      [{ev.get('title')}] {str(ev.get('text'))[:200]}", flush=True)
    for lang in ("en", "hi", "hinglish"):
        sub = [r for r in rows if r["lang"] == lang]
        print(f"{lang:8} {sum(r['ok'] for r in sub)}/{len(sub)}")
    print(f"total    {sum(r['ok'] for r in rows)}/{len(rows)}")
    Path("build").mkdir(exist_ok=True)
    Path("build/live_test.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
