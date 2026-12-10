import asyncio
import base64
import mimetypes
from collections.abc import Sequence
from datetime import UTC, datetime
from itertools import accumulate
from uuid import UUID

import httpx
from pydantic import BaseModel

from cozitopia_cli.errors import CozitopiaError
from cozitopia_cli.markdown import image_links, mermaid_asset_name, mermaid_blocks
from cozitopia_cli.mermaid import render_diagrams
from cozitopia_cli.repo import LocalDoc, resolve_image
from cozitopia_cli.supabase import RETURN_ROWS, UPSERT, checked

PNG_TYPE = "image/png"


class Asset(BaseModel):
    name: str
    content_type: str
    data_base64: str


class PreparedDoc(BaseModel):
    doc: LocalDoc
    assets: list[Asset]


class SyncResult(BaseModel):
    synced: int
    deleted: int


def encode(data: bytes) -> str:
    return base64.b64encode(data).decode("ascii")


def photo_assets(doc: LocalDoc) -> list[Asset]:
    return [
        Asset(
            name=link,
            content_type=mimetypes.guess_type(link)[0] or "application/octet-stream",
            data_base64=encode(resolve_image(doc, link).read_bytes()),
        )
        for link in image_links(doc.body)
    ]


def mermaid_assets(diagrams: Sequence[bytes]) -> list[Asset]:
    return [
        Asset(
            name=mermaid_asset_name(index),
            content_type=PNG_TYPE,
            data_base64=encode(diagram),
        )
        for index, diagram in enumerate(diagrams)
    ]


async def prepare_docs(
    docs: Sequence[LocalDoc], command: Sequence[str] | None = None
) -> list[PreparedDoc]:
    blocks = [mermaid_blocks(doc.body) for doc in docs]
    diagrams = await render_diagrams(
        [block for doc_blocks in blocks for block in doc_blocks], command
    )
    ends = list(accumulate(len(doc_blocks) for doc_blocks in blocks))
    return [
        PreparedDoc(
            doc=doc,
            assets=mermaid_assets(diagrams[end - len(doc_blocks) : end])
            + photo_assets(doc),
        )
        for doc, doc_blocks, end in zip(docs, blocks, ends, strict=True)
    ]


def doc_row(doc: LocalDoc, home_id: UUID, synced_at: str) -> dict[str, object]:
    meta = doc.frontmatter
    return {
        "home_id": str(home_id),
        "number": meta.id,
        "slug": doc.slug,
        "title": meta.title,
        "lang": meta.lang,
        "summary": meta.summary,
        "locations": meta.locations,
        "tags": meta.tags,
        "body": doc.body,
        "author": meta.author,
        "created": meta.created.isoformat(),
        "updated": meta.updated.isoformat(),
        "deleted_at": None,
        "synced_at": synced_at,
    }


async def upsert_docs(
    client: httpx.AsyncClient, rows: list[dict[str, object]]
) -> dict[int, UUID]:
    if not rows:
        return {}
    response = checked(
        await client.post(
            "/docs",
            params={"on_conflict": "home_id,number", "select": "id,number"},
            headers=UPSERT,
            json=rows,
        )
    )
    return {row["number"]: UUID(row["id"]) for row in response.json()}


async def mark_deleted(
    client: httpx.AsyncClient, home_id: UUID, kept: tuple[list[int], str]
) -> int:
    numbers, deleted_at = kept
    params = {"home_id": f"eq.{home_id}", "deleted_at": "is.null", "select": "number"}
    if numbers:
        params["number"] = f"not.in.({','.join(map(str, numbers))})"
    response = checked(
        await client.patch(
            "/docs", params=params, headers=RETURN_ROWS, json={"deleted_at": deleted_at}
        )
    )
    return len(response.json())


async def replace_assets(
    client: httpx.AsyncClient, doc_id: UUID, assets: Sequence[Asset]
) -> None:
    checked(await client.delete("/doc_assets", params={"doc_id": f"eq.{doc_id}"}))
    if assets:
        checked(
            await client.post(
                "/doc_assets",
                json=[{"doc_id": str(doc_id)} | asset.model_dump() for asset in assets],
            )
        )


async def sync_docs(
    client: httpx.AsyncClient, home_id: UUID, prepared: Sequence[PreparedDoc]
) -> SyncResult:
    now = datetime.now(UTC).isoformat()
    numbers = [item.doc.frontmatter.id for item in prepared]
    doc_ids, deleted = await asyncio.gather(
        upsert_docs(client, [doc_row(item.doc, home_id, now) for item in prepared]),
        mark_deleted(client, home_id, (numbers, now)),
    )
    missing = set(numbers) - doc_ids.keys()
    if missing:
        raise CozitopiaError(f"upsert returned no row for ids {sorted(missing)}")
    await asyncio.gather(
        *(
            replace_assets(client, doc_ids[item.doc.frontmatter.id], item.assets)
            for item in prepared
        )
    )
    return SyncResult(synced=len(prepared), deleted=deleted)
