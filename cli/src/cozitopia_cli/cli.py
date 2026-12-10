import asyncio
import subprocess
import sys
from collections.abc import Awaitable, Callable
from datetime import date
from pathlib import Path
from typing import Annotated
from uuid import UUID

import httpx
import typer
from loguru import logger

from cozitopia_cli.check import check_repo
from cozitopia_cli.comments import format_comments, list_comments, resolve_comments
from cozitopia_cli.errors import CozitopiaError
from cozitopia_cli.link import find_shared_home, link_home
from cozitopia_cli.new_doc import NewDocRequest, create_doc
from cozitopia_cli.repo import DocsRepo, load_docs
from cozitopia_cli.supabase import SupabaseSettings, create_client, fetch_home_id
from cozitopia_cli.sync import prepare_docs, sync_docs
from cozitopia_cli.tags import format_app_tags, list_app_tags

app = typer.Typer(no_args_is_help=True, help="Docs of one Cozitopia home in git.")
docs_app = typer.Typer(no_args_is_help=True, help="Create, check and sync Docs.")
comments_app = typer.Typer(no_args_is_help=True, help="Read and resolve Comments.")
tags_app = typer.Typer(no_args_is_help=True, help="Read app Tags.")
app.add_typer(docs_app, name="docs")
app.add_typer(comments_app, name="comments")
app.add_typer(tags_app, name="tags")


@app.callback()
def configure_logging() -> None:
    logger.remove()
    logger.add(
        sys.stdout,
        format="{message}",
        level="INFO",
        filter=lambda r: r["level"].no < 30,
    )
    logger.add(sys.stderr, format="{level}: {message}", level="WARNING")


def current_repo() -> DocsRepo:
    return DocsRepo.at(Path.cwd())


def run_remote[T](action: Callable[[httpx.AsyncClient], Awaitable[T]]) -> T:
    async def with_client() -> T:
        async with create_client(SupabaseSettings.from_env()) as client:
            return await action(client)

    return asyncio.run(with_client())


def fail(error: Exception) -> typer.Exit:
    logger.error(str(error))
    return typer.Exit(1)


def git_author() -> str:
    result = subprocess.run(
        ["git", "config", "user.name"], capture_output=True, text=True, check=False
    )
    author = result.stdout.strip()
    if not author:
        raise CozitopiaError("set git config user.name first")
    return author


def ensure_valid(repo: DocsRepo) -> None:
    problems = check_repo(repo)
    for problem in problems:
        logger.error(str(problem))
    if problems:
        raise CozitopiaError(f"{len(problems)} problems found")


@docs_app.command("new")
def docs_new(
    title: str, lang: Annotated[str, typer.Option(help="Language code")] = "de"
) -> None:
    try:
        repo = current_repo()
        request = NewDocRequest(
            title=title, lang=lang, author=git_author(), today=date.today()
        )
        path = create_doc(repo, request)
    except (CozitopiaError, FileExistsError, ValueError) as error:
        raise fail(error) from error
    logger.info(repo.relative(path))


@docs_app.command("check")
def docs_check() -> None:
    try:
        repo = current_repo()
        ensure_valid(repo)
    except CozitopiaError as error:
        raise fail(error) from error
    logger.info(f"{len(repo.doc_paths())} Docs ok")


@docs_app.command("link-home")
def docs_link_home(email1: str, email2: str) -> None:
    async def link(client: httpx.AsyncClient) -> str:
        home = await find_shared_home(client, [email1, email2])
        await link_home(client, home)
        return home.name

    try:
        current_repo()
        name = run_remote(link)
    except (CozitopiaError, httpx.HTTPError) as error:
        raise fail(error) from error
    logger.info(f"linked to home {name}")


@docs_app.command("sync")
def docs_sync() -> None:
    try:
        repo = current_repo()
        ensure_valid(repo)
        docs = load_docs(repo)

        async def sync(client: httpx.AsyncClient) -> str:
            home_id, prepared = await asyncio.gather(
                fetch_home_id(client), prepare_docs(docs)
            )
            result = await sync_docs(client, home_id, prepared)
            return f"synced {result.synced} Docs, marked {result.deleted} as deleted"

        summary = run_remote(sync)
    except (CozitopiaError, httpx.HTTPError) as error:
        raise fail(error) from error
    logger.info(summary)


@comments_app.command("list")
def comments_list(
    include_resolved: Annotated[
        bool, typer.Option("--all", help="Also show resolved Comments")
    ] = False,
) -> None:
    async def fetch(client: httpx.AsyncClient) -> str:
        home_id = await fetch_home_id(client)
        return format_comments(await list_comments(client, home_id, include_resolved))

    try:
        current_repo()
        output = run_remote(fetch)
    except (CozitopiaError, httpx.HTTPError) as error:
        raise fail(error) from error
    logger.info(output)


@comments_app.command("resolve")
def comments_resolve(comment_ids: list[UUID]) -> None:
    async def resolve(client: httpx.AsyncClient) -> int:
        return await resolve_comments(client, comment_ids)

    try:
        current_repo()
        count = run_remote(resolve)
    except (CozitopiaError, httpx.HTTPError) as error:
        raise fail(error) from error
    logger.info(f"resolved {count} Comments")


@tags_app.command("list")
def tags_list() -> None:
    async def fetch(client: httpx.AsyncClient) -> str:
        home_id = await fetch_home_id(client)
        return format_app_tags(await list_app_tags(client, home_id))

    try:
        current_repo()
        output = run_remote(fetch)
    except (CozitopiaError, httpx.HTTPError) as error:
        raise fail(error) from error
    logger.info(output)
