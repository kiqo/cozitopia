from collections import defaultdict
from datetime import UTC, datetime
from uuid import UUID

import httpx
from pydantic import BaseModel

from cozitopia_cli.errors import CozitopiaError
from cozitopia_cli.repo import REPO_NAME
from cozitopia_cli.supabase import UPSERT, checked, in_filter


class Home(BaseModel):
    id: UUID
    name: str


async def find_shared_home(client: httpx.AsyncClient, emails: list[str]) -> Home:
    wanted = sorted({email.strip().lower() for email in emails})
    profiles = checked(
        await client.get(
            "/profiles", params={"select": "id", "email": in_filter(wanted)}
        )
    ).json()
    if len(profiles) != len(wanted):
        raise CozitopiaError("not every email belongs to a Cozitopia account")
    user_ids = {profile["id"] for profile in profiles}
    members = checked(
        await client.get(
            "/home_members",
            params={
                "select": "home_id,user_id,homes(name)",
                "user_id": in_filter(user_ids),
            },
        )
    ).json()
    users_by_home: defaultdict[str, set[str]] = defaultdict(set)
    names = {}
    for member in members:
        users_by_home[member["home_id"]].add(member["user_id"])
        names[member["home_id"]] = member["homes"]["name"]
    shared = [home_id for home_id, users in users_by_home.items() if users == user_ids]
    if len(shared) != 1:
        raise CozitopiaError(
            f"expected one home with all these homies, found {len(shared)}"
        )
    return Home(id=UUID(shared[0]), name=names[shared[0]])


async def link_home(client: httpx.AsyncClient, home: Home) -> None:
    checked(
        await client.post(
            "/doc_libraries",
            params={"on_conflict": "repo"},
            headers=UPSERT,
            json={
                "repo": REPO_NAME,
                "home_id": str(home.id),
                "linked_at": datetime.now(UTC).isoformat(),
            },
        )
    )
