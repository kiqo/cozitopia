from collections import defaultdict
from collections.abc import Sequence
from uuid import UUID

import httpx

from cozitopia_cli.remote_models import DOC_REF_SELECT, AppTag, DocRef
from cozitopia_cli.supabase import checked


async def list_app_tags(client: httpx.AsyncClient, home_id: UUID) -> list[AppTag]:
    response = checked(
        await client.get(
            "/doc_tags",
            params={
                "select": f"tag,{DOC_REF_SELECT}",
                "docs.home_id": f"eq.{home_id}",
                "docs.deleted_at": "is.null",
                "order": "tag.asc",
            },
        )
    )
    return [AppTag.model_validate(row) for row in response.json()]


def format_app_tags(tags: Sequence[AppTag]) -> str:
    by_doc: defaultdict[DocRef, list[str]] = defaultdict(list)
    for app_tag in tags:
        by_doc[app_tag.doc].append(app_tag.tag)
    lines = [
        f"{doc.heading}\n  tags: [{', '.join(by_doc[doc])}]"
        for doc in sorted(by_doc, key=lambda ref: ref.number)
    ]
    return "\n".join(lines) if lines else "no app Tags"
