import json
from uuid import UUID

import httpx
import pytest
import respx

from cozitopia_cli.errors import CozitopiaError
from cozitopia_cli.link import Home, find_shared_home, link_home

ANNA, BEN = (
    "aaaaaaaa-0000-0000-0000-000000000001",
    "aaaaaaaa-0000-0000-0000-000000000002",
)
OTHER_HOME = "33333333-3333-3333-3333-333333333333"


def member(home: str, user: str) -> dict[str, object]:
    return {"home_id": home, "user_id": user, "homes": {"name": f"home {home[:2]}"}}


async def test_find_shared_home_returns_the_only_shared_home(
    context: tuple[respx.MockRouter, httpx.AsyncClient, str],
) -> None:
    supabase_mock, client, home_id = context
    profiles = supabase_mock.get("/profiles").respond(json=[{"id": ANNA}, {"id": BEN}])
    supabase_mock.get("/home_members").respond(
        json=[member(home_id, ANNA), member(home_id, BEN), member(OTHER_HOME, ANNA)]
    )

    home = await find_shared_home(client, ["Anna@Example.com", "ben@example.com"])

    assert str(home.id) == home_id
    assert profiles.calls.last.request.url.params["email"] == (
        'in.("anna@example.com","ben@example.com")'
    )


@pytest.mark.parametrize("shared_homes", [0, 2])
async def test_find_shared_home_fails_without_single_home(
    context: tuple[respx.MockRouter, httpx.AsyncClient, str], shared_homes: int
) -> None:
    supabase_mock, client, home_id = context
    homes = [home_id, OTHER_HOME][:shared_homes]
    supabase_mock.get("/profiles").respond(json=[{"id": ANNA}, {"id": BEN}])
    supabase_mock.get("/home_members").respond(
        json=[member(home, user) for home in homes for user in (ANNA, BEN)]
    )

    with pytest.raises(CozitopiaError, match=f"found {shared_homes}"):
        await find_shared_home(client, ["anna@example.com", "ben@example.com"])


async def test_link_home_upserts_library(
    context: tuple[respx.MockRouter, httpx.AsyncClient, str],
) -> None:
    supabase_mock, client, home_id = context
    upsert = supabase_mock.post("/doc_libraries").respond(201)

    await link_home(client, Home(id=UUID(home_id), name="Cozy"))

    body = json.loads(upsert.calls.last.request.content)
    assert (body["repo"], body["home_id"]) == ("cozitopia-docs", home_id)
    assert upsert.calls.last.request.url.params["on_conflict"] == "repo"
