from collections import defaultdict
from pathlib import Path

from pydantic import BaseModel, ValidationError

from cozitopia_cli.errors import DocFormatError
from cozitopia_cli.ids import read_ids
from cozitopia_cli.markdown import image_links
from cozitopia_cli.repo import (
    MAX_PHOTO_BYTES,
    PHOTO_SUFFIXES,
    DocsRepo,
    LocalDoc,
    load_doc,
    resolve_image,
)
from cozitopia_cli.slug import NON_ALPHANUMERIC


class Problem(BaseModel):
    path: str
    message: str

    def __str__(self) -> str:
        return f"{self.path}: {self.message}"


def validation_messages(error: ValidationError) -> list[str]:
    return [
        f"{'.'.join(map(str, detail['loc'])) or 'frontmatter'}: {detail['msg']}"
        for detail in error.errors()
    ]


def photo_problem(path: Path) -> str | None:
    if path.suffix.lower() == ".svg":
        return "SVG files are not allowed, use a Mermaid block"
    if path.suffix.lower() not in PHOTO_SUFFIXES:
        return f"photo type {path.suffix or '(none)'} is not allowed"
    if path.stat().st_size > MAX_PHOTO_BYTES:
        return f"photo is larger than {MAX_PHOTO_BYTES // 1024} KB"
    return None


def image_problems(repo: DocsRepo, doc: LocalDoc) -> list[str]:
    assets_dir = repo.assets_dir.resolve()
    problems = []
    for link in image_links(doc.body):
        target = resolve_image(doc, link)
        if not target.is_relative_to(assets_dir):
            problems.append(f"image {link} must be in assets/")
        elif not target.is_file():
            problems.append(f"image {link} does not exist")
        elif (problem := photo_problem(target)) is not None:
            problems.append(f"image {link}: {problem}")
    return problems


def doc_problems(repo: DocsRepo, doc: LocalDoc) -> list[str]:
    slug_problem = (
        []
        if NON_ALPHANUMERIC.sub("-", doc.slug).strip("-") == doc.slug
        else ["file name must be a lowercase kebab-case slug"]
    )
    return slug_problem + image_problems(repo, doc)


def asset_problems(repo: DocsRepo) -> list[Problem]:
    if not repo.assets_dir.is_dir():
        return []
    return [
        Problem(path=repo.relative(path), message=message)
        for path in sorted(repo.assets_dir.rglob("*"))
        if path.is_file()
        and path.name != ".gitkeep"
        and (message := photo_problem(path)) is not None
    ]


def layout_problems(repo: DocsRepo) -> list[Problem]:
    if not repo.docs_dir.is_dir():
        return [Problem(path="docs", message="folder is missing")]
    return [
        Problem(path=repo.relative(path), message="only .md files directly in docs/")
        for path in sorted(repo.docs_dir.iterdir())
        if path.is_dir() or path.suffix != ".md"
    ]


def id_problems(repo: DocsRepo, docs: list[LocalDoc]) -> list[Problem]:
    files_by_id: defaultdict[int, list[str]] = defaultdict(list)
    for doc in docs:
        files_by_id[doc.frontmatter.id].append(repo.relative(doc.path))
    recorded = read_ids(repo.ids_file)
    duplicates = [
        Problem(path=", ".join(files), message=f"id {doc_id} is used more than once")
        for doc_id, files in sorted(files_by_id.items())
        if len(files) > 1
    ]
    unrecorded = [
        Problem(
            path=files[0],
            message=f"id {doc_id} is not in .cozitopia/ids, use cozitopia docs new",
        )
        for doc_id, files in sorted(files_by_id.items())
        if doc_id not in recorded
    ]
    return duplicates + unrecorded


def check_repo(repo: DocsRepo) -> list[Problem]:
    problems = layout_problems(repo) + asset_problems(repo)
    docs = []
    for path in repo.doc_paths():
        relative = repo.relative(path)
        try:
            doc = load_doc(path)
        except DocFormatError as error:
            problems.append(Problem(path=relative, message=str(error)))
            continue
        except ValidationError as error:
            problems.extend(
                Problem(path=relative, message=message)
                for message in validation_messages(error)
            )
            continue
        docs.append(doc)
        problems.extend(
            Problem(path=relative, message=message)
            for message in doc_problems(repo, doc)
        )
    return problems + id_problems(repo, docs)
