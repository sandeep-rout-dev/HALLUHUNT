"""One-time seeding of the first 150 AI-drafted question groups.

    python scripts/seed_drafts.py            # refuses if data/groups already has groups
    python scripts/seed_drafts.py --force    # overwrite (destroys human edits!)

Every group is written with status "draft" and empty snippets. Humans verify
them in the annotation tool. After seeding, the JSONL files are the source of
truth; this script is kept only as a record of where the drafts came from.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

import seed_drafts_part1  # noqa: E402
import seed_drafts_part2  # noqa: E402
from seed_helpers import DRAFTS  # noqa: E402

from halluhunt.dataset.schema import QuestionGroup  # noqa: E402
from halluhunt.dataset.store import DEFAULT_DATA_DIR, groups_dir, load_groups, save_group  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA_DIR)
    args = parser.parse_args()

    existing, _ = load_groups(args.data)
    if existing and not args.force:
        print(f"refusing: {len(existing)} groups already exist (use --force to overwrite)")
        return 1
    if args.force:
        for f in groups_dir(args.data).glob("*.jsonl"):
            f.unlink()

    seed_drafts_part1.build()
    seed_drafts_part2.build()
    groups = [QuestionGroup.model_validate(d) for d in DRAFTS]  # fail loudly on any invalid draft
    for g in groups:
        save_group(g, args.data)
    print(f"seeded {len(groups)} draft groups ({len(groups) * 3} questions)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
