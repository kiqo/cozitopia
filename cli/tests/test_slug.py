import pytest

from cozitopia_cli.slug import slugify


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("PV Schneefang", "pv-schneefang"),
        ("Größe der Fenster öffnen", "groesse-der-fenster-oeffnen"),
        ("  Heizung: Wartung & Kosten!  ", "heizung-wartung-kosten"),
        ("Café Ecke", "cafe-ecke"),
    ],
)
def test_slugify(title: str, expected: str) -> None:
    result = slugify(title)

    assert result == expected


def test_slugify_rejects_empty_slug() -> None:
    with pytest.raises(ValueError, match="empty"):
        slugify("!!!")
