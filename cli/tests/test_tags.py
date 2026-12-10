from uuid import UUID

import httpx
import respx

from cozitopia_cli.tags import format_app_tags, list_app_tags


async def test_list_app_tags_groups_by_doc(
    context: tuple[respx.MockRouter, httpx.AsyncClient, str],
    doc_ref_row: dict[str, object],
) -> None:
    supabase_mock, client, home_id = context
    supabase_mock.get("/doc_tags").respond(
        json=[
            {"tag": "ice", "docs": doc_ref_row},
            {"tag": "safety", "docs": doc_ref_row},
        ]
    )

    output = format_app_tags(await list_app_tags(client, UUID(home_id)))

    assert output == "#1 docs/schneefang.md: Schneefang\n  tags: [ice, safety]"
