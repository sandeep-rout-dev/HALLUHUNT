"""Read and write question groups as JSON Lines, one file per category.

JSONL keeps the dataset diff-friendly in git: one group per line, sorted by id.
Writes go to a temporary file first and are then swapped in, so a crash never
leaves a half-written file.
"""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from pydantic import ValidationError

from .schema import Category, QuestionGroup

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"


@dataclass
class LoadError:
    file: str
    line: int
    message: str


def groups_dir(data_dir: Path) -> Path:
    return data_dir / "groups"


def category_file(data_dir: Path, category: Category) -> Path:
    return groups_dir(data_dir) / f"{category.value}.jsonl"


def load_groups(data_dir: Path = DEFAULT_DATA_DIR) -> tuple[list[QuestionGroup], list[LoadError]]:
    """Load every group. Invalid lines are reported, not raised, so one typo can't hide the rest."""
    groups: list[QuestionGroup] = []
    errors: list[LoadError] = []
    for path in sorted(groups_dir(data_dir).glob("*.jsonl")):
        for lineno, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if not raw.strip():
                continue
            try:
                group = QuestionGroup.model_validate(json.loads(raw))
            except (json.JSONDecodeError, ValidationError) as exc:
                errors.append(LoadError(path.name, lineno, _short(exc)))
                continue
            if path.stem != group.category.value:
                errors.append(LoadError(path.name, lineno, f"{group.id} belongs in {group.category.value}.jsonl"))
                continue
            groups.append(group)
    return groups, errors


def save_group(group: QuestionGroup, data_dir: Path = DEFAULT_DATA_DIR) -> None:
    """Insert or replace one group in its category file."""
    path = category_file(data_dir, group.category)
    rows = _read_rows(path)
    rows[group.id] = group.model_dump(mode="json", exclude_defaults=False)
    _write_rows(path, rows)


def delete_group(group_id: str, category: Category, data_dir: Path = DEFAULT_DATA_DIR) -> bool:
    path = category_file(data_dir, category)
    rows = _read_rows(path)
    if rows.pop(group_id, None) is None:
        return False
    _write_rows(path, rows)
    return True


def next_id(category: Category, existing: list[QuestionGroup]) -> str:
    numbers = [int(g.id.rsplit("-", 1)[1]) for g in existing if g.category is category]
    return f"{category.value}-{(max(numbers, default=0) + 1):03d}"


def _read_rows(path: Path) -> dict[str, dict]:
    if not path.exists():
        return {}
    rows = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            row = json.loads(raw)
            rows[row["id"]] = row
    return rows


def _write_rows(path: Path, rows: dict[str, dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "".join(json.dumps(rows[k], ensure_ascii=False) + "\n" for k in sorted(rows))
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(text)
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def _short(exc: Exception) -> str:
    if isinstance(exc, ValidationError):
        return "; ".join(f"{'.'.join(map(str, e['loc'])) or 'group'}: {e['msg']}" for e in exc.errors())
    return str(exc)
