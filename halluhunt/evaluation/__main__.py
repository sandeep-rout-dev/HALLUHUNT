"""Build and use the claim-level gold set.

    python -m halluhunt.evaluation collect            ask the local chatbots (needs Ollama running)
    python -m halluhunt.evaluation claims             split the answers into claims to label
    python -m halluhunt.evaluation progress           how much has been labelled
    python -m halluhunt.evaluation predict [--no-translit]   run the checker on every claim (slow, resumable)
    python -m halluhunt.evaluation report NAME        accuracy against NAME's labels, and calibration
    python -m halluhunt.evaluation agreement A B      Cohen's kappa between two annotators
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from pathlib import Path

import httpx

from halluhunt.dataset.agreement import cohen_kappa, interpret
from halluhunt.dataset.store import DEFAULT_DATA_DIR

from . import claimset as cs
from .calibrate import MIN_LABELS, Calibrator, fit
from .metrics import bootstrap_ci, confusion, ece, prf, reliability

BUILD = Path("build")


def predictions_path(variant: str) -> Path:
    return BUILD / f"predictions_{variant}.jsonl"


def load_predictions(variant: str) -> dict[str, dict]:
    path = predictions_path(variant)
    if not path.exists():
        return {}
    return {r["id"]: r for r in (json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip())}


def through_outages(check, pause: float = 30, give_up_after: float = 3 * 3600):
    """Run `check()`, waiting for the internet to come back if it drops. A batch run takes hours."""
    waited = 0.0
    while True:
        try:
            return check()
        except httpx.TransportError as exc:
            if waited >= give_up_after:
                raise
            if not waited:
                print(f"no connection ({type(exc).__name__}), waiting...", flush=True)
            time.sleep(pause)
            waited += pause or 1


def predict(claims: list[cs.ClaimItem], answers: dict[str, cs.Answer], variant: str, checker) -> None:
    done = load_predictions(variant)
    BUILD.mkdir(exist_ok=True)
    with predictions_path(variant).open("a", encoding="utf-8", newline="\n") as fh:
        for i, c in enumerate(claims, 1):
            # The claim's text is stored too: if the claims are rebuilt, stale predictions are redone.
            if c.id in done and done[c.id]["text"] == c.text:
                continue
            verdict, mistake = through_outages(
                lambda: checker.check_claim(c.text, answers[c.answer_id].question, answers[c.answer_id].answer))
            verdict.pop("all_scores", None)
            fh.write(json.dumps({"id": c.id, "text": c.text, "verdict": verdict, "mistake": mistake}, ensure_ascii=False) + "\n")
            fh.flush()
            print(f"{i}/{len(claims)} {verdict['label']:20} {c.text[:90]}", flush=True)


def evaluate(claims: list[cs.ClaimItem], labels: dict[str, cs.ClaimLabel], preds: dict[str, dict], cal: Calibrator | None) -> dict:
    rows = [(c, labels[c.id].label, preds[c.id]["verdict"]) for c in claims
            if c.id in labels and c.id in preds and labels[c.id].label != "bad_claim"]
    if not rows:
        return {"n": 0}
    gold, pred = [g for _, g, _ in rows], [v["label"] for _, _, v in rows]
    out = {"n": len(rows), "overall": prf(gold, pred), "confusion": confusion(gold, pred), "by_language": {}}
    out["macro_f1_95ci"] = bootstrap_ci(gold, pred, [c.group_id for c, _, _ in rows])
    for lang in ("en", "hi", "hinglish"):
        sub = [(g, p) for (c, g, _), p in zip(rows, pred) if c.lang == lang]
        if sub:
            out["by_language"][lang] = prf([g for g, _ in sub], [p for _, p in sub])
    if cal:
        probs = [cal.probabilities(v) for _, _, v in rows]
        best = [max(p, key=p.get) for p in probs]
        conf = [max(p.values()) for p in probs]
        right = [b == g for b, g in zip(best, gold)]
        out["calibrated"] = {"overall": prf(gold, best), "ece": ece(conf, right), "reliability": reliability(conf, right)}
    return out


def show(title: str, r: dict) -> None:
    print(f"\n== {title}: {r['n']} claims")
    if not r["n"]:
        return
    o, (lo, hi) = r["overall"], r["macro_f1_95ci"]
    print(f"   macro F1 {o['macro_f1']:.2f} (95% interval {lo:.2f}-{hi:.2f}), accuracy {o['accuracy']:.0%}")
    for c, m in o["classes"].items():
        print(f"   {c:20} precision {m['precision']:.2f}  recall {m['recall']:.2f}  F1 {m['f1']:.2f}  (n={m['support']})")
    if o["false_called_supported"] is not None:
        print(f"   false claims called supported: {o['false_called_supported']:.0%}")
    for lang, m in r["by_language"].items():
        print(f"   {lang:9} macro F1 {m['macro_f1']:.2f}  accuracy {m['accuracy']:.0%}  (n={m['n']})")
    if "calibrated" in r:
        k = r["calibrated"]
        print(f"   calibrated: macro F1 {k['overall']['macro_f1']:.2f}, calibration error {k['ece']:.3f}")


def main(argv: list[str] | None = None) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m halluhunt.evaluation")
    ap.add_argument("--data", type=Path, default=DEFAULT_DATA_DIR)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("collect")
    p.add_argument("--models", nargs="+", default=["qwen3:8b", "deepseek-r1:8b"])
    p.add_argument("--fraction", type=float, default=0.22)
    sub.add_parser("claims")
    sub.add_parser("progress")
    p = sub.add_parser("predict")
    p.add_argument("--no-translit", action="store_true", help="ablation: leave Hinglish as it is")
    p.add_argument("--half", choices=["calibration", "test", "both"], default="both",
                   help="while improving the checker, look at the calibration half only")
    p = sub.add_parser("report")
    p.add_argument("annotator", help="the person whose labels count as the truth for the test half")
    p.add_argument("--practice", nargs="*", default=[], help="label files for calibration, later ones win")
    p = sub.add_parser("agreement")
    p.add_argument("a")
    p.add_argument("b")
    args = ap.parse_args(argv)

    if args.cmd == "collect":
        from .collect import collect

        print(f"{collect(args.data, args.models, args.fraction, log=lambda m: print(m, flush=True))} answers")
        return 0
    if args.cmd == "claims":
        labelled = list((cs.claims_dir(args.data) / "labels").glob("*.jsonl"))
        if labelled and cs.load_claims(args.data):
            print("refusing: claims are already labelled, and rebuilding them could detach the labels")
            return 1
        from halluhunt.pipeline.retrieve import Retriever

        cs.save_claims(args.data, cs.build_claims(cs.load_answers(args.data), Retriever().subject))

    claims = cs.load_claims(args.data)
    if args.cmd in ("claims", "progress"):
        print(f"{len(claims)} claims from {len(cs.load_answers(args.data))} answers")
        print("  by language:", dict(Counter(c.lang for c in claims)), " by split:", dict(Counter(c.split for c in claims)))
        for f in sorted((cs.claims_dir(args.data) / "labels").glob("*.jsonl")):
            print(f"  {f.stem}:", dict(Counter(x.label for x in cs.load_labels(args.data, f.stem).values())))
        return 0
    if args.cmd == "predict":
        from halluhunt.pipeline.checker import Checker
        from halluhunt.pipeline.translit import Identity

        checker = Checker(transliterator=Identity()) if args.no_translit else Checker()
        claims = [c for c in claims if args.half in ("both", c.split)]
        answers = {a.id: a for a in cs.load_answers(args.data)}
        predict(claims, answers, "no_translit" if args.no_translit else "full", checker)
        return 0
    if args.cmd == "agreement":
        a, b = cs.load_labels(args.data, args.a), cs.load_labels(args.data, args.b)
        both = sorted(a.keys() & b.keys())
        if not both:
            print("no claims labelled by both")
            return 1
        x, y = [a[i].label for i in both], [b[i].label for i in both]
        k = cohen_kappa(x, y)
        print(f"{len(both)} claims, kappa {k:.2f} ({interpret(k)}), raw agreement {sum(p == q for p, q in zip(x, y)) / len(both):.0%}")
        print("disagreements:", ", ".join(i for i, p, q in zip(both, x, y) if p != q) or "none")
        return 0

    if cs._safe(args.annotator) in cs.MACHINE:
        print("refusing: the test half must be labelled by a person, not by an AI")
        return 1
    labels, preds = cs.load_labels(args.data, args.annotator), load_predictions("full")
    practice: dict[str, cs.ClaimLabel] = {}
    for name in [*args.practice, args.annotator]:
        practice |= cs.load_labels(args.data, name)
    cal_part, test_part = ([c for c in claims if c.split == s] for s in ("calibration", "test"))
    usable = [c for c in cal_part if c.id in practice and c.id in preds and practice[c.id].label != "bad_claim"]
    cal = None
    try:
        cal = fit([preds[c.id]["verdict"] for c in usable], [practice[c.id].label for c in usable])
        cal.save(args.data / "models" / "calibration.json")
    except ValueError as exc:
        print(f"no calibration yet: {exc} (minimum {MIN_LABELS})")
    own = cs.own_labels(labels)
    result = {"test": evaluate(test_part, own, preds, cal)}
    show("TEST half (the number to report)", result["test"])
    if len(own) < len(labels):
        result["test_with_revised"] = evaluate(test_part, labels, preds, cal)
        show(f"TEST half with {len(labels) - len(own)} revised labels included", result["test_with_revised"])
    ablation = load_predictions("no_translit")
    if ablation:
        result["test_no_translit"] = evaluate(test_part, own, ablation, None)
        show("TEST half without Hinglish handling", result["test_no_translit"])
    BUILD.mkdir(exist_ok=True)
    (BUILD / "evaluation.json").write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
