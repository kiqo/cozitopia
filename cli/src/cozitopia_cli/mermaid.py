import asyncio
import shutil
from collections.abc import Sequence
from pathlib import Path
from tempfile import TemporaryDirectory

from cozitopia_cli.errors import MermaidError

NPX_MERMAID_CLI = ("npx", "-y", "-p", "@mermaid-js/mermaid-cli", "mmdc")
PUPPETEER_CONFIG = '{"args": ["--no-sandbox"]}'
MERMAID_CONFIG = '{"htmlLabels": false, "flowchart": {"htmlLabels": false}}'
MAX_PARALLEL_RENDERS = 4


def write_block_files(source: str, directory: Path) -> list[str]:
    directory.mkdir()
    input_path, puppeteer_path = directory / "in.mmd", directory / "puppeteer.json"
    mermaid_path, output_path = directory / "mermaid.json", directory / "out.svg"
    input_path.write_text(source, encoding="utf-8")
    puppeteer_path.write_text(PUPPETEER_CONFIG)
    mermaid_path.write_text(MERMAID_CONFIG)
    return [
        *("-i", str(input_path), "-o", str(output_path)),
        *("-p", str(puppeteer_path), "-c", str(mermaid_path), "-q"),
    ]


def read_svg(directory: Path) -> bytes | None:
    output_path = directory / "out.svg"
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
    svg = await asyncio.to_thread(read_svg, directory)
    if process.returncode != 0 or svg is None:
        raise MermaidError(f"mermaid-cli failed: {output.decode(errors='replace')}")
    return svg


def mermaid_command() -> tuple[str, ...]:
    return ("mmdc",) if shutil.which("mmdc") else NPX_MERMAID_CLI


async def render_svgs(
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
