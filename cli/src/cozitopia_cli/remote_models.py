from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

DOC_REF_SELECT = "docs!inner(number,slug,title)"


class DocRef(BaseModel):
    model_config = ConfigDict(frozen=True)

    number: int
    slug: str
    title: str

    @property
    def heading(self) -> str:
        return f"#{self.number} docs/{self.slug}.md: {self.title}"


class Author(BaseModel):
    display_name: str


class Comment(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    id: UUID
    body: str
    status: str
    created_at: datetime
    author: Author | None = Field(default=None, alias="profiles")
    doc: DocRef = Field(alias="docs")


class AppTag(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    tag: str
    doc: DocRef = Field(alias="docs")
