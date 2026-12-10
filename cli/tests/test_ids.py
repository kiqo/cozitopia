from pathlib import Path

import pytest

from cozitopia_cli.ids import append_id, next_id, read_ids


@pytest.mark.parametrize(
    ("doc_ids", "recorded", "expected"),
    [([], [], 1), ([1, 2], [1, 2], 3), ([1], [1, 2, 7], 8), ([4], [], 5)],
)
def test_next_id(doc_ids: list[int], recorded: list[int], expected: int) -> None:
    result = next_id(doc_ids, recorded)

    assert result == expected


def test_append_id_keeps_existing_ids(tmp_path: Path) -> None:
    path = tmp_path / ".cozitopia" / "ids"
    path.parent.mkdir()
    path.write_text("1\n2")

    append_id(path, 3)

    assert read_ids(path) == {1, 2, 3}
    assert path.read_text() == "1\n2\n3\n"
