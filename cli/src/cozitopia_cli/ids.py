from collections.abc import Iterable
from itertools import chain
from pathlib import Path


def read_ids(path: Path) -> set[int]:
    if not path.exists():
        return set()
    return {int(line) for line in path.read_text().split() if line.strip()}


def next_id(doc_ids: Iterable[int], recorded_ids: Iterable[int]) -> int:
    return max(chain(doc_ids, recorded_ids), default=0) + 1


def append_id(path: Path, doc_id: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    existing = path.read_text() if path.exists() else ""
    separator = "" if not existing or existing.endswith("\n") else "\n"
    path.write_text(f"{existing}{separator}{doc_id}\n")
