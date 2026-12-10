import re
from datetime import date
from typing import Annotated, Self

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    StringConstraints,
    field_validator,
    model_validator,
)

from cozitopia_cli.errors import DocFormatError

TAG_PATTERN = r"^[a-z0-9-]{1,32}$"
LOCATION_PATTERN = r"^(indoor|outdoor)/[a-z0-9]+(-[a-z0-9]+)*$"
LANG_PATTERN = r"^[a-z]{2}$"
MAX_TAGS = 10
FRONTMATTER_BLOCK = re.compile(r"\A---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|\Z)(.*)\Z", re.S)

Tag = Annotated[str, StringConstraints(pattern=TAG_PATTERN)]
Location = Annotated[str, StringConstraints(pattern=LOCATION_PATTERN)]
NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Frontmatter(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    id: Annotated[StrictInt, Field(gt=0)]
    title: NonEmptyText
    tags: Annotated[list[Tag], Field(max_length=MAX_TAGS)]
    locations: list[Location]
    lang: Annotated[str, StringConstraints(pattern=LANG_PATTERN)]
    created: date
    updated: date
    author: NonEmptyText
    summary: str

    @field_validator("tags", "locations")
    @classmethod
    def reject_duplicates(cls, values: list[str]) -> list[str]:
        duplicates = sorted({value for value in values if values.count(value) > 1})
        if duplicates:
            raise ValueError(f"duplicate entries: {', '.join(duplicates)}")
        return values

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        if self.updated < self.created:
            raise ValueError("updated must not be before created")
        return self


class ParsedDoc(BaseModel):
    frontmatter: Frontmatter
    body: str


def split_frontmatter(text: str) -> tuple[dict[str, object], str]:
    match = FRONTMATTER_BLOCK.match(text)
    if match is None:
        raise DocFormatError("missing frontmatter between --- lines")
    try:
        raw = yaml.safe_load(match.group(1))
    except yaml.YAMLError as error:
        raise DocFormatError(f"invalid YAML frontmatter: {error}") from error
    if not isinstance(raw, dict):
        raise DocFormatError("frontmatter must be a YAML mapping")
    return raw, match.group(2)


def parse_doc(text: str) -> ParsedDoc:
    raw, body = split_frontmatter(text)
    return ParsedDoc(frontmatter=Frontmatter.model_validate(raw), body=body)
