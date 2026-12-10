import base64
import json
from uuid import UUID

import httpx
import respx

from cozitopia_cli.repo import DocsRepo, load_docs
from cozitopia_cli.sync import prepare_docs, sync_docs

DOC_ID = "22222222-2222-2222-2222-222222222222"


async def test_prepare_docs_builds_mermaid_and_photo_assets(
    docs_repo: DocsRepo, fake_mermaid_cli: list[str]
) -> None:
    docs = load_docs(docs_repo)

    prepared = await prepare_docs(docs, fake_mermaid_cli)

    assets = prepared[0].assets
    assert [asset.name for asset in assets] == [
        "mermaid-0.svg",
        "mermaid-1.svg",
        "../assets/roof.jpg",
    ]
    assert [asset.content_type for asset in assets] == [
        "image/svg+xml",
        "image/svg+xml",
        "image/jpeg",
    ]
    assert base64.b64decode(assets[2].data_base64) == b"jpeg-bytes"


async def test_sync_docs_upserts_replaces_assets_and_soft_deletes(
    docs_repo: DocsRepo,
    fake_mermaid_cli: list[str],
    context: tuple[respx.MockRouter, httpx.AsyncClient, str],
) -> None:
    supabase_mock, client, home_id = context
    prepared = await prepare_docs(load_docs(docs_repo), fake_mermaid_cli)
    upsert = supabase_mock.post("/docs").respond(json=[{"id": DOC_ID, "number": 1}])
    soft_delete = supabase_mock.patch("/docs").respond(json=[{"number": 7}])
    delete_assets = supabase_mock.delete("/doc_assets").respond(204)
    insert_assets = supabase_mock.post("/doc_assets").respond(201)

    result = await sync_docs(client, UUID(home_id), prepared)

    row = json.loads(upsert.calls.last.request.content)[0]
    assert (result.synced, result.deleted) == (1, 1)
    assert row["number"] == 1 and row["deleted_at"] is None
    assert row["body"] == prepared[0].doc.body
    assert upsert.calls.last.request.url.params["on_conflict"] == "home_id,number"
    assert soft_delete.calls.last.request.url.params["number"] == "not.in.(1)"
    assert delete_assets.calls.last.request.url.params["doc_id"] == f"eq.{DOC_ID}"
    assert len(json.loads(insert_assets.calls.last.request.content)) == 3
