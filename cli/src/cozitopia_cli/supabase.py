import os
from collections.abc import Iterable
from uuid import UUID

import httpx
from dotenv import load_dotenv
from pydantic import BaseModel, SecretStr

from cozitopia_cli.errors import CozitopiaError, SupabaseError
from cozitopia_cli.repo import REPO_NAME

SECRETS_FILE = "secrets.env"
UPSERT = {"Prefer": "resolution=merge-duplicates,return=representation"}
RETURN_ROWS = {"Prefer": "return=representation"}


class SupabaseSettings(BaseModel):
    url: str
    secret_key: SecretStr

    @classmethod
    def from_env(cls) -> "SupabaseSettings":
        load_dotenv(SECRETS_FILE)
        values = {
            name: os.environ.get(name, "")
            for name in ("SUPABASE_URL", "SUPABASE_SECRET_KEY")
        }
        missing = [name for name, value in values.items() if not value]
        if missing:
            raise CozitopiaError(f"missing in {SECRETS_FILE}: {', '.join(missing)}")
        return cls(
            url=values["SUPABASE_URL"],
            secret_key=SecretStr(values["SUPABASE_SECRET_KEY"]),
        )


def create_client(settings: SupabaseSettings) -> httpx.AsyncClient:
    key = settings.secret_key.get_secret_value()
    return httpx.AsyncClient(
        base_url=f"{settings.url.rstrip('/')}/rest/v1",
        headers={"apikey": key, "Authorization": f"Bearer {key}"},
        timeout=60,
    )


def checked(response: httpx.Response) -> httpx.Response:
    if response.is_error:
        raise SupabaseError(
            f"{response.status_code} {response.request.method} "
            f"{response.request.url.path}: {response.text}"
        )
    return response


def in_filter(values: Iterable[object]) -> str:
    return f"in.({','.join(f'"{value}"' for value in values)})"


async def fetch_home_id(client: httpx.AsyncClient) -> UUID:
    response = checked(
        await client.get(
            "/doc_libraries", params={"select": "home_id", "repo": f"eq.{REPO_NAME}"}
        )
    )
    rows = response.json()
    if not rows:
        raise CozitopiaError(
            f"{REPO_NAME} is not linked to a home, run cozitopia docs link-home"
        )
    return UUID(rows[0]["home_id"])
