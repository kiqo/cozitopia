from pathlib import Path

from pydantic import BaseModel

from cozitopia_cli.errors import DocFormatError, NotADocsRepoError
from cozitopia_cli.frontmatter import Frontmatter, parse_doc

REPO_NAME = "cozitopia-docs"
MAX_PHOTO_BYTES = 300 * 1024
PHOTO_SUFFIXES = frozenset({".jpg", ".jpeg", ".png", ".webp", ".gif"})


class DocsRepo(BaseModel):
    root: Path

    @classmethod
    def at(cls, root: Path) -> "DocsRepo":
        if not (root / ".cozitopia").is_dir():
            raise NotADocsRepoError(
                f"run inside a {REPO_NAME} checkout (no .cozitopia folder)"
            )
        return cls(root=root)

    @property
    def docs_dir(self) -> Path:
        return self.root / "docs"

    @property
    def assets_dir(self) -> Path:
        return self.root / "assets"

    @property
    def ids_file(self) -> Path:
        return self.root / ".cozitopia" / "ids"

    def doc_paths(self) -> list[Path]:
        return sorted(self.docs_dir.glob("*.md"))

    def relative(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()


class LocalDoc(BaseModel):
    path: Path
    frontmatter: Frontmatter
    body: str

    @property
    def slug(self) -> str:
        return self.path.stem


def load_doc(path: Path) -> LocalDoc:
    try:
        parsed = parse_doc(path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as error:
        raise DocFormatError("file is not UTF-8") from error
    return LocalDoc(path=path, frontmatter=parsed.frontmatter, body=parsed.body)


def load_docs(repo: DocsRepo) -> list[LocalDoc]:
    return [load_doc(path) for path in repo.doc_paths()]


def resolve_image(doc: LocalDoc, link: str) -> Path:
    return (doc.path.parent / link).resolve()
