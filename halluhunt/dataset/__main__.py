"""Command line for the dataset.

    python -m halluhunt.dataset check [--links]   quality checks (exit 1 on errors)
    python -m halluhunt.dataset stats             counts by category, language and status
    python -m halluhunt.dataset sample [--fraction 0.2]   pick the agreement sample
    python -m halluhunt.dataset agreement A B     Cohen's kappa between two annotators
    python -m halluhunt.dataset export [--all]    flat per-question JSONL for the audit
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from .agreement import agreement_report, load_labels, save_sample, stratified_sample
from .checks import check_links, run_checks
from .schema import Status
from .store import DEFAULT_DATA_DIR, load_groups


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # Devanagari on Windows consoles
    parser = argparse.ArgumentParser(prog="python -m halluhunt.dataset")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_DIR)
    sub = parser.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check")
    p.add_argument("--links", action="store_true", help="also request every source URL (network)")
    sub.add_parser("stats")
    p = sub.add_parser("sample")
    p.add_argument("--fraction", type=float, default=0.2)
    p.add_argument("--seed", type=int, default=42)
    p = sub.add_parser("agreement")
    p.add_argument("annotator_a")
    p.add_argument("annotator_b")
    p = sub.add_parser("export")
    p.add_argument("--all", action="store_true", help="include unverified groups (default: verified only)")
    p.add_argument("--out", type=Path, default=Path("build/questions.jsonl"))
    args = parser.parse_args(argv)

    groups, load_errors = load_groups(args.data)

    if args.cmd == "check":
        for e in load_errors:
            print(f"ERROR  load       {e.file}:{e.line}  {e.message}")
        issues = run_checks(groups)
        if args.links:
            issues += check_links(groups)
        order = {"error": 0, "warn": 1, "info": 2}
        for i in sorted(issues, key=lambda i: (order[i.level], i.code, i.group_id or "")):
            print(f"{i.level.upper():6} {i.code:24} {i.group_id or '-':22} {i.message}")
        return 1 if load_errors or any(i.level == "error" for i in issues) else 0

    if args.cmd == "stats":
        print(f"{len(groups)} groups, {len(groups) * 3} questions\n")
        for title, counter in [
            ("category", Counter(g.category.value for g in groups)),
            ("status", Counter(g.status.value for g in groups)),
            ("difficulty", Counter(g.difficulty.value for g in groups)),
            ("answer type", Counter(g.answer_type.value for g in groups)),
            ("trap type", Counter(g.trap_type.value for g in groups if g.trap_type)),
            ("sensitive domain", Counter(g.sensitive_domain.value for g in groups if g.sensitive_domain)),
        ]:
            print(f"{title}:")
            for k, v in sorted(counter.items()):
                print(f"  {k:18} {v:4}")
        print(f"time-sensitive:      {sum(g.time_sensitive for g in groups):4}")
        return 0

    if args.cmd == "sample":
        ids = stratified_sample([g for g in groups if g.status is not Status.REJECTED], args.fraction, args.seed)
        save_sample(args.data, ids)
        print(f"sample of {len(ids)} groups written to {args.data / 'annotations' / 'sample.json'}")
        return 0

    if args.cmd == "agreement":
        report = agreement_report(load_labels(args.data, args.annotator_a), load_labels(args.data, args.annotator_b))
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "export":
        chosen = [g for g in groups if args.all or g.status is Status.VERIFIED]
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("w", encoding="utf-8", newline="\n") as fh:
            for g in chosen:
                for row in g.flat_questions():
                    fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"{len(chosen) * 3} questions from {len(chosen)} groups -> {args.out}")
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
