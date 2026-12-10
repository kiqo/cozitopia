from collections import defaultdict
from collections.abc import Sequence
from datetime import UTC, datetime
from uuid import UUID

import httpx

from cozitopia_cli.errors import CozitopiaError
from cozitopia_cli.remote_models import DOC_REF_SELECT, Comment, DocRef
from cozitopia_cli.supabase import RETURN_ROWS, checked, in_filter


async def list_comments(
    client: httpx.AsyncClient, home_id: UUID, include_resolved: bool
) -> list[Comment]:
    params = {
        "select": f"id,body,status,created_at,profiles(display_name),{DOC_REF_SELECT}",
        "docs.home_id": f"eq.{home_id}",
        "order": "created_at.asc",
    } | ({} if include_resolved else {"status": "eq.OPEN"})
    response = checked(await client.get("/doc_comments", params=params))
    return [Comment.model_validate(row) for row in response.json()]


def format_comments(comments: Sequence[Comment]) -> str:
    by_doc: defaultdict[DocRef, list[Comment]] = defaultdict(list)
    for comment in comments:
        by_doc[comment.doc].append(comment)
    blocks = []
    for doc in sorted(by_doc, key=lambda ref: ref.number):
        lines = [doc.heading]
        for comment in by_doc[doc]:
            author = comment.author.display_name if comment.author else "unknown"
            lines.append(
                f"- {comment.created_at.date().isoformat()} {author} "
                f"[{comment.status}] {comment.id}"
            )
            lines.extend(f"  {line}" for line in comment.body.splitlines())
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) if blocks else "no Comments"


async def resolve_comments(
    client: httpx.AsyncClient, comment_ids: Sequence[UUID]
) -> int:
    response = checked(
        await client.patch(
            "/doc_comments",
            params={"id": in_filter(comment_ids), "select": "id"},
            headers=RETURN_ROWS,
            json={"status": "RESOLVED", "resolved_at": datetime.now(UTC).isoformat()},
        )
    )
    missing = set(comment_ids) - {UUID(row["id"]) for row in response.json()}
    if missing:
        raise CozitopiaError(
            f"Comments not found: {', '.join(sorted(map(str, missing)))}"
        )
    return len(comment_ids)
