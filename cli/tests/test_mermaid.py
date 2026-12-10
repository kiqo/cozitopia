import sys

import pytest

from cozitopia_cli.errors import MermaidError
from cozitopia_cli.mermaid import render_diagrams


async def test_render_diagrams_keeps_block_order(fake_mermaid_cli: list[str]) -> None:
    blocks = ["graph TD\nA-->B", "graph LR\nC-->D", "pie\n"]

    diagrams = await render_diagrams(blocks, fake_mermaid_cli)

    assert diagrams == [f"<png>{block}</png>".encode() for block in blocks]


async def test_render_diagrams_raises_on_failure() -> None:
    command = [sys.executable, "-c", "import sys; print('bad diagram'); sys.exit(1)"]

    with pytest.raises(MermaidError, match="bad diagram"):
        await render_diagrams(["graph TD"], command)
