import json
from uuid import UUID

import httpx
import pytest
import respx

from cozitopia_cli.comments import format_comments, list_comments, resolve_comments
from cozitopia_cli.errors import CozitopiaError

COMMENT_ID = UUID("44444444-4444-4444-4444-444444444444")


async def test_list_comments_formats_open_comments_by_doc(
    context: tuple[respx.MockRouter, httpx.AsyncClient, str],
    doc_ref_row: dict[str, object],
) -> None:
    supabase_mock, client, home_id = context
    route = supabase_mock.get("/doc_comments").respond(
        json=[
            {
                "id": str(COMMENT_ID),
                "body": "Bitte Preise ergänzen.\nDanke",
                "status": "OPEN",
                "created_at": "2026-12-09T08:00:00+00:00",
                "profiles": {"display_name": "Anna"},
                "docs": doc_ref_row,
            }
        ]
    )

    output = format_comments(await list_comments(client, UUID(home_id), False))

    params = route.calls.last.request.url.params
    assert (params["status"], params["docs.home_id"]) == ("eq.OPEN", f"eq.{home_id}")
    assert output == (
        "#1 docs/schneefang.md: Schneefang\n"
        f"- 2026-12-09 Anna [OPEN] {COMMENT_ID}\n"
        "  Bitte Preise ergänzen.\n"
        "  Danke"
    )


async def test_resolve_comments_sets_status(
    context: tuple[respx.MockRouter, httpx.AsyncClient, str],
) -> None:
    supabase_mock, client, _ = context
    route = supabase_mock.patch("/doc_comments").respond(json=[{"id": str(COMMENT_ID)}])

    count = await resolve_comments(client, [COMMENT_ID])

    assert count == 1
    assert json.loads(route.calls.last.request.content)["status"] == "RESOLVED"


async def test_resolve_comments_reports_unknown_ids(
    context: tuple[respx.MockRouter, httpx.AsyncClient, str],
) -> None:
    supabase_mock, client, _ = context
    supabase_mock.patch("/doc_comments").respond(json=[])

    with pytest.raises(CozitopiaError, match=str(COMMENT_ID)):
        await resolve_comments(client, [COMMENT_ID])
