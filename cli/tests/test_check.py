from collections.abc import Callable
from pathlib import Path

import pytest

from cozitopia_cli.check import check_repo
from cozitopia_cli.repo import MAX_PHOTO_BYTES, DocsRepo


def test_check_accepts_valid_repo(docs_repo: DocsRepo) -> None:
    problems = check_repo(docs_repo)

    assert problems == []


@pytest.mark.parametrize(
    "case",
    [
        ("second.md", ("x", "x"), "used more than once"),
        ("other.md", ("id: 1", "id: 2"), "not in .cozitopia/ids"),
        ("Bad_Name.md", ("id: 1", "id: 1"), "kebab-case"),
        ("missing.md", ("roof.jpg", "gone.jpg"), "does not exist"),
        ("outside.md", ("../assets/roof.jpg", "../roof.jpg"), "must be in assets/"),
        ("broken.md", ("lang: de", "lang: german"), "lang"),
    ],
)
def test_check_reports_doc_problems(
    docs_repo: DocsRepo,
    write_doc: Callable[[str, str], Path],
    case: tuple[str, tuple[str, str], str],
) -> None:
    name, (old, new), message = case
    source = (docs_repo.docs_dir / "schneefang.md").read_text(encoding="utf-8")
    write_doc(name, source.replace(old, new))

    problems = check_repo(docs_repo)

    assert any(message in str(problem) for problem in problems)


@pytest.mark.parametrize(
    ("asset", "size", "message"),
    [
        ("plan.svg", 10, "SVG files are not allowed"),
        ("big.jpg", MAX_PHOTO_BYTES + 1, "larger than 300 KB"),
        ("notes.txt", 10, "not allowed"),
    ],
)
def test_check_reports_asset_problems(
    docs_repo: DocsRepo, asset: str, size: int, message: str
) -> None:
    (docs_repo.assets_dir / asset).write_bytes(b"x" * size)

    problems = check_repo(docs_repo)

    assert [problem.path for problem in problems if message in problem.message] == [
        f"assets/{asset}"
    ]
