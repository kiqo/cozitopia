import pytest
from pydantic import ValidationError

from cozitopia_cli.errors import DocFormatError
from cozitopia_cli.frontmatter import parse_doc


def test_parse_doc_keeps_body_unchanged(valid_doc_text: str) -> None:
    parsed = parse_doc(valid_doc_text)

    assert parsed.frontmatter.id == 1
    assert parsed.frontmatter.locations == ["outdoor/roof"]
    assert valid_doc_text.endswith(parsed.body)
    assert parsed.body.startswith("\nText with a Source.")


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("id: 1", "id: 0"),
        ("id: 1", 'id: "1"'),
        ("tags: [roof, winter]", "tags: [Roof]"),
        ("tags: [roof, winter]", f"tags: [{', '.join(f't{n}' for n in range(11))}]"),
        ("tags: [roof, winter]", "tags: [roof, roof]"),
        ("locations: [outdoor/roof]", "locations: [roof]"),
        ("locations: [outdoor/roof]", "locations: [indoor/Living_Room]"),
        ("lang: de", "lang: deu"),
        ("updated: 2026-12-10", "updated: 2026-11-10"),
        ("summary:", "sources: []\nsummary:"),
        ('title: "Schneefang"', 'title: ""'),
    ],
)
def test_parse_doc_rejects_invalid_frontmatter(
    valid_doc_text: str, old: str, new: str
) -> None:
    text = valid_doc_text.replace(old, new, 1)

    with pytest.raises(ValidationError):
        parse_doc(text)


@pytest.mark.parametrize(
    "text", ["no frontmatter", "---\n[a\n---\n", "---\n- a\n---\n"]
)
def test_parse_doc_rejects_bad_format(text: str) -> None:
    with pytest.raises(DocFormatError):
        parse_doc(text)
