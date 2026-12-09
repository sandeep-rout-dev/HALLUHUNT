"""Compare transliteration strategies on our 150 Hinglish questions (step 2b).

    python scripts/eval_translit.py

Metrics (all imperfect, which is why there are three):
- chrF vs the parallel Hindi question. A proxy: the Hindi questions are free
  translations, not transliterations, and spell names in Devanagari.
- Name preservation: share of mid-sentence capitalised names (Taj Mahal, PM
  Kisan) that survive unchanged in the output, i.e. can still be searched.
- Seconds per sentence on CPU.
"""

from __future__ import annotations

import json
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from halluhunt.dataset.schema import Lang  # noqa: E402
from halluhunt.dataset.store import load_groups  # noqa: E402
from halluhunt.pipeline.translit import HybridTransliterator, Identity, ModelTransliterator  # noqa: E402


def chrf(hyp: str, ref: str, n: int = 6, beta: float = 2.0) -> float:
    """chrF (Popović 2015): F-score over character n-grams, spaces removed, averaged over n=1..6."""
    h, r = hyp.replace(" ", ""), ref.replace(" ", "")
    precs, recs = [], []
    for k in range(1, n + 1):
        hg = Counter(h[i:i + k] for i in range(len(h) - k + 1))
        rg = Counter(r[i:i + k] for i in range(len(r) - k + 1))
        if not hg or not rg:
            continue
        overlap = sum((hg & rg).values())
        precs.append(overlap / sum(hg.values()))
        recs.append(overlap / sum(rg.values()))
    if not precs:
        return 0.0
    p, rc = sum(precs) / len(precs), sum(recs) / len(recs)
    return 0.0 if p + rc == 0 else (1 + beta**2) * p * rc / (beta**2 * p + rc) * 100


def names(text: str) -> list[str]:
    words = re.findall(r"[A-Za-z][\w\-]*", text)
    return [w for i, w in enumerate(words) if i > 0 and (w[0].isupper() or w.isupper())]


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    groups, _ = load_groups()
    src = [g.questions[Lang.HINGLISH] for g in groups]
    ref = [g.questions[Lang.HI] for g in groups]
    marian = ModelTransliterator("ar5entum/marianMT_bi_dev_rom_tl")
    systems = [Identity(), marian, ModelTransliterator("ar5entum/bart_rom_dev_tl"), HybridTransliterator(),
               HybridTransliterator(fallback=marian)]
    rows, examples = [], {}
    for sys_ in systems:
        t = time.time()
        out = sys_(src)
        secs = (time.time() - t) / len(src)
        score = sum(chrf(o, r) for o, r in zip(out, ref)) / len(src)
        total = kept = 0
        for s, o in zip(src, out):
            for nm in names(s):
                total += 1
                kept += nm in o
        rows.append({"system": sys_.name, "chrF": round(score, 1), "names_kept": round(kept / max(total, 1), 3),
                     "sec_per_sentence": round(secs, 3)})
        examples[sys_.name] = out[:6]
        print(rows[-1], flush=True)

    out_dir = Path("build"); out_dir.mkdir(exist_ok=True)
    (out_dir / "translit_eval.json").write_text(json.dumps({"rows": rows, "examples": examples, "sources": src[:6]},
                                                           ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n| System | chrF vs Hindi question | Names kept | Sec / sentence |\n|---|---|---|---|")
    for r in rows:
        print(f"| {r['system']} | {r['chrF']} | {r['names_kept']:.0%} | {r['sec_per_sentence']} |")
    print("\nExamples:")
    for i, s in enumerate(src[:6]):
        print(f"\n  IN : {s}")
        for name, outs in examples.items():
            print(f"  {name:32}: {outs[i]}")


if __name__ == "__main__":
    main()
