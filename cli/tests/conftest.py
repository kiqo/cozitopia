import sys
from collections.abc import AsyncIterator, Callable, Iterator
from pathlib import Path

import httpx
import pytest
import respx

from cozitopia_cli.repo import DocsRepo

BASE_URL = "https://project.supabase.co/rest/v1"
HOME_ID = "11111111-1111-1111-1111-111111111111"

VALID_DOC = """---
id: 1
title: "Schneefang"
tags: [roof, winter]
locations: [outdoor/roof]
lang: de
created: 2026-12-01
updated: 2026-12-10
author: Verena
summary: "Short summary."
---

Text with a Source.[^1]

```mermaid
flowchart TD
    A --> B
```

![Roof](../assets/roof.jpg)

```mermaid
flowchart LR
    C --> D
```

[^1]: Example: https://example.com
"""


@pytest.fixture
def valid_doc_text() -> str:
    return VALID_DOC


@pytest.fixture
def home_id() -> str:
    return HOME_ID


@pytest.fixture
def docs_repo(tmp_path: Path) -> DocsRepo:
    (tmp_path / ".cozitopia").mkdir()
    (tmp_path / ".cozitopia" / "ids").write_text("1\n")
    (tmp_path / "docs").mkdir()
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "roof.jpg").write_bytes(b"jpeg-bytes")
    (tmp_path / "docs" / "schneefang.md").write_text(VALID_DOC, encoding="utf-8")
    return DocsRepo(root=tmp_path)


@pytest.fixture
def write_doc(docs_repo: DocsRepo) -> Callable[[str, str], Path]:
    def write(name: str, text: str) -> Path:
        path = docs_repo.docs_dir / name
        path.write_text(text, encoding="utf-8")
        return path

    return write


@pytest.fixture
def supabase_mock() -> Iterator[respx.MockRouter]:
    with respx.mock(base_url=BASE_URL, assert_all_called=True) as router:
        yield router


@pytest.fixture
async def client() -> AsyncIterator[httpx.AsyncClient]:
    async with httpx.AsyncClient(base_url=BASE_URL) as async_client:
        yield async_client


@pytest.fixture
def doc_ref_row() -> dict[str, object]:
    return {"number": 1, "slug": "schneefang", "title": "Schneefang"}


@pytest.fixture
def fake_mermaid_cli(tmp_path: Path) -> list[str]:
    script = tmp_path / "fake_mmdc.py"
    script.write_text(
        "import sys\n"
        "args = sys.argv[1:]\n"
        "source = open(args[args.index('-i') + 1]).read()\n"
        "open(args[args.index('-o') + 1], 'w').write(f'<png>{source}</png>')\n"
    )
    return [sys.executable, str(script)]


@pytest.fixture
def context(
    supabase_mock: respx.MockRouter, client: httpx.AsyncClient, home_id: str
) -> tuple[respx.MockRouter, httpx.AsyncClient, str]:
    return supabase_mock, client, home_id
