import json
import sys
from pathlib import Path

import pytest

from cozitopia_cli.errors import MermaidError
from cozitopia_cli.mermaid import render_svgs, write_block_files


async def test_render_svgs_keeps_block_order(fake_mermaid_cli: list[str]) -> None:
    blocks = ["graph TD\nA-->B", "graph LR\nC-->D", "pie\n"]

    svgs = await render_svgs(blocks, fake_mermaid_cli)

    assert svgs == [f"<svg>{block}</svg>".encode() for block in blocks]


async def test_render_svgs_raises_on_failure() -> None:
    command = [sys.executable, "-c", "import sys; print('bad diagram'); sys.exit(1)"]

    with pytest.raises(MermaidError, match="bad diagram"):
        await render_svgs(["graph TD"], command)


def test_write_block_files_disables_html_labels(tmp_path: Path) -> None:
    directory = tmp_path / "block"

    arguments = write_block_files("flowchart TD\n    A --> B", directory)

    config_path = Path(arguments[arguments.index("-c") + 1])
    assert json.loads(config_path.read_text())["flowchart"]["htmlLabels"] is False
