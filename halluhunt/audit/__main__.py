"""Compare chatbots on verified questions.

    python -m halluhunt.audit pick                      choose the question groups (once)
    python -m halluhunt.audit status                    what is done and what is missing
    python -m halluhunt.audit collect --models A B      ask local chatbots (needs Ollama running)
    python -m halluhunt.audit sheet FILE.csv            prompts to paste into a chatbot's website
    python -m halluhunt.audit import FILE.csv NAME      read the filled-in sheet as chatbot NAME
    python -m halluhunt.audit check                     run the checker on every answer (slow, resumable)
    python -m halluhunt.audit report                    write report.md and report.json
    python -m halluhunt.audit measure-error ANNOTATOR   recompute the checker's error rates from the test labels

Add --trial before the command to rehearse on unverified drafts. Its files stay in build/audit_trial.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from halluhunt.dataset.store import DEFAULT_DATA_DIR, load_groups
from halluhunt.evaluation import claimset as cs

from . import run, stats
from .report import build, to_markdown


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(prog="python -m halluhunt.audit")
    ap.add_argument("--data", type=Path, default=DEFAULT_DATA_DIR)
    ap.add_argument("--trial", action="store_true", help="rehearse on unverified drafts, in build/audit_trial")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("pick").add_argument("--n", type=int, default=50)
    sub.add_parser("status")
    sub.add_parser("collect").add_argument("--models", nargs="+", default=["qwen3:8b", "deepseek-r1:8b"])
    sub.add_parser("sheet").add_argument("file", type=Path)
    p = sub.add_parser("import")
    p.add_argument("file", type=Path)
    p.add_argument("name")
    sub.add_parser("check")
    sub.add_parser("report")
    sub.add_parser("measure-error").add_argument("annotator")
    args = ap.parse_args(argv)

    folder = Path("build/audit_trial") if args.trial else args.data / "audit"
    error_file = args.data / "models" / "checker_error.json"
    all_groups, _ = load_groups(args.data)

    if args.cmd == "pick":
        if run.load_picked(folder):
            print("refusing: the audit's questions are already chosen, and changing them later could bias the result")
            return 1
        ids = run.pick(all_groups, {a.group_id for a in cs.load_answers(args.data)}, args.n)
        run.save_picked(folder, ids)
        print(f"{len(ids)} groups chosen: {folder / 'groups.json'}")
        return 0
    if args.cmd == "measure-error":
        from halluhunt.evaluation.__main__ import load_predictions

        if cs._safe(args.annotator) in cs.MACHINE:
            print("refusing: the checker's error must be measured on labels made by a person")
            return 1
        err = stats.measure(cs.load_claims(args.data), cs.load_labels(args.data, args.annotator),
                            load_predictions("full"), run.fingerprint())
        err.save(error_file)
        print(f"catches {err.caught:.0%} of false claims, wrongly flags {err.false_alarm:.0%} of the others")
        return 0

    picked = run.load_picked(folder)
    if not picked:
        print("no questions chosen yet: run the pick command first")
        return 1
    groups = run.ready(all_groups, picked, drafts=args.trial)
    if args.cmd == "status":
        version, verdicts = run.fingerprint(), {(v.model, v.question_id): v for v in run.load_verdicts(folder)}
        print(f"{len(groups)} of {len(picked)} question groups ready")
        answers = run.load_answers(folder)
        for model, n in sorted(Counter(a.model for a in answers).items()):
            checked = sum(run.is_current(verdicts.get((a.model, a.question_id)), a, version)
                          for a in answers if a.model == model)
            print(f"  {model}: {n} of {len(groups) * 3} questions answered, {checked} answers checked")
        return 0
    if not groups:
        print("none of the chosen groups is verified yet: check them in the annotation tool first")
        return 1

    try:
        if args.cmd == "collect":
            versions = run.local_versions()
            missing = [m for m in args.models if m not in versions]
            if missing:
                print(f"not installed in Ollama: {', '.join(missing)}. Installed: {', '.join(versions)}")
                return 1
            run.collect(folder, groups, args.models, versions=versions, log=lambda m: print(m, flush=True))
        elif args.cmd == "sheet":
            run.write_sheet(args.file, groups)
            print(f"{len(groups) * 3} prompts written to {args.file}")
        elif args.cmd == "import":
            print(f"{run.import_sheet(folder, args.file, args.name, groups)} answers saved for {args.name}")
        elif args.cmd == "check":
            from halluhunt.pipeline.checker import Checker

            run.check(folder, Checker(), run.fingerprint(), log=lambda m: print(m, flush=True))
        else:
            result = build(groups, run.load_answers(folder), run.load_verdicts(folder),
                           stats.CheckerError.load(error_file), run.fingerprint(), drafts=args.trial)
            (folder / "report.json").write_text(json.dumps(result, ensure_ascii=False, indent=1) + "\n",
                                                encoding="utf-8", newline="\n")
            text = to_markdown(result)
            (folder / "report.md").write_text(text, encoding="utf-8", newline="\n")
            print(text)
    except (ValueError, FileExistsError) as exc:
        print(f"stopped: {exc}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
