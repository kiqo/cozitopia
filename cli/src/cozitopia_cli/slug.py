import re
import unicodedata

GERMAN_LETTERS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "ß": "ss"})
NON_ALPHANUMERIC = re.compile(r"[^a-z0-9]+")


def slugify(title: str) -> str:
    ascii_title = (
        unicodedata.normalize("NFKD", title.lower().translate(GERMAN_LETTERS))
        .encode("ascii", "ignore")
        .decode()
    )
    slug = NON_ALPHANUMERIC.sub("-", ascii_title).strip("-")
    if not slug:
        raise ValueError("title gives an empty file name")
    return slug
