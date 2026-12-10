import json
from datetime import date
from pathlib import Path

from pydantic import BaseModel

from cozitopia_cli.ids import append_id, next_id, read_ids
from cozitopia_cli.repo import DocsRepo, load_docs
from cozitopia_cli.slug import slugify

BODY_SKELETONS = {
    "de": (
        "## Überblick\n\n"
        "Eine Aussage mit Quelle.[^1]\n\n"
        "[^1]: Quelle: Titel der Seite, https://example.com\n"
    ),
    "en": (
        "## Overview\n\n"
        "A statement with a Source.[^1]\n\n"
        "[^1]: Source: title of the page, https://example.com\n"
    ),
}


class NewDocRequest(BaseModel):
    title: str
    lang: str
    author: str
    today: date


def render_new_doc(doc_id: int, request: NewDocRequest) -> str:
    day = request.today.isoformat()
    frontmatter = "\n".join(
        [
            "---",
            f"id: {doc_id}",
            f"title: {json.dumps(request.title, ensure_ascii=False)}",
            "tags: []",
            "locations: []",
            f"lang: {request.lang}",
            f"created: {day}",
            f"updated: {day}",
            f"author: {json.dumps(request.author, ensure_ascii=False)}",
            'summary: ""',
            "---",
        ]
    )
    body = BODY_SKELETONS.get(request.lang, BODY_SKELETONS["en"])
    return f"{frontmatter}\n\n{body}"


def create_doc(repo: DocsRepo, request: NewDocRequest) -> Path:
    path = repo.docs_dir / f"{slugify(request.title)}.md"
    if path.exists():
        raise FileExistsError(f"{repo.relative(path)} already exists")
    doc_id = next_id(
        (doc.frontmatter.id for doc in load_docs(repo)), read_ids(repo.ids_file)
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_new_doc(doc_id, request), encoding="utf-8")
    append_id(repo.ids_file, doc_id)
    return path
