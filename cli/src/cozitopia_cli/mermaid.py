import asyncio
import shutil
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

from cozitopia_cli.errors import MermaidError

NPX_MERMAID_CLI = ("npx", "-y", "-p", "@mermaid-js/mermaid-cli", "mmdc")
PUPPETEER_CONFIG = '{"args": ["--no-sandbox"]}'
MAX_PARALLEL_RENDERS = 4
PNG_SCALE = "2"


def write_block_files(source: str, directory: Path) -> list[str]:
    directory.mkdir()
    input_path, config_path = directory / "in.mmd", directory / "puppeteer.json"
    input_path.write_text(source, encoding="utf-8")
    config_path.write_text(PUPPETEER_CONFIG)
    return [
        *("-i", str(input_path), "-o", str(directory / "out.png")),
        *("-p", str(config_path), "-s", PNG_SCALE, "-b", "transparent", "-q"),
    ]


def read_png(directory: Path) -> bytes | None:
    output_path = directory / "out.png"
    return output_path.read_bytes() if output_path.is_file() else None


async def render_block(
    source: str, directory: Path, context: tuple[Sequence[str], asyncio.Semaphore]
) -> bytes:
    command, limiter = context
    arguments = await asyncio.to_thread(write_block_files, source, directory)
    async with limiter:
        process = await asyncio.create_subprocess_exec(
            *command,
            *arguments,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
        )
        output, _ = await process.communicate()
    png = await asyncio.to_thread(read_png, directory)
    if process.returncode != 0 or png is None:
        raise MermaidError(f"mermaid-cli failed: {output.decode(errors='replace')}")
    return png


def mermaid_command() -> tuple[str, ...]:
    return ("mmdc",) if shutil.which("mmdc") else NPX_MERMAID_CLI


async def render_diagrams(
    blocks: Sequence[str], command: Sequence[str] | None = None
) -> list[bytes]:
    if not blocks:
        return []
    context = (command or mermaid_command(), asyncio.Semaphore(MAX_PARALLEL_RENDERS))
    with TemporaryDirectory(prefix="cozitopia-mermaid-") as temp:
        return list(
            await asyncio.gather(
                *(
                    render_block(block, Path(temp) / str(index), context)
                    for index, block in enumerate(blocks)
                )
            )
        )
