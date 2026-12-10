from datetime import date

import pytest

from cozitopia_cli.check import check_repo
from cozitopia_cli.frontmatter import parse_doc
from cozitopia_cli.ids import read_ids
from cozitopia_cli.new_doc import NewDocRequest, create_doc
from cozitopia_cli.repo import DocsRepo


@pytest.fixture
def request_de() -> NewDocRequest:
    return NewDocRequest(
        title="Heizung: Wartung", lang="de", author="Verena", today=date(2026, 12, 10)
    )


def test_create_doc_uses_next_unused_id(
    docs_repo: DocsRepo, request_de: NewDocRequest
) -> None:
    docs_repo.ids_file.write_text("1\n2\n")

    path = create_doc(docs_repo, request_de)

    parsed = parse_doc(path.read_text(encoding="utf-8"))
    assert path.name == "heizung-wartung.md"
    assert parsed.frontmatter.id == 3
    assert parsed.frontmatter.title == "Heizung: Wartung"
    assert "[^1]: Quelle:" in parsed.body
    assert read_ids(docs_repo.ids_file) == {1, 2, 3}
    assert check_repo(docs_repo) == []


def test_create_doc_refuses_existing_file(
    docs_repo: DocsRepo, request_de: NewDocRequest
) -> None:
    create_doc(docs_repo, request_de)

    with pytest.raises(FileExistsError):
        create_doc(docs_repo, request_de)
