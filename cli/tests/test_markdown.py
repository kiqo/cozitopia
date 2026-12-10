from cozitopia_cli.frontmatter import parse_doc
from cozitopia_cli.markdown import image_links, mermaid_asset_name, mermaid_blocks


def test_mermaid_blocks_in_file_order(valid_doc_text: str) -> None:
    body = parse_doc(valid_doc_text).body

    blocks = mermaid_blocks(body)

    assert blocks == ["flowchart TD\n    A --> B\n", "flowchart LR\n    C --> D\n"]
    assert mermaid_asset_name(1) == "mermaid-1.svg"


def test_image_links_skip_remote_and_duplicates() -> None:
    body = (
        "![a](../assets/a.jpg) ![b](https://example.com/b.png) "
        '![c](../assets/c.png "Title") ![a2](../assets/a.jpg)'
    )

    links = image_links(body)

    assert links == ["../assets/a.jpg", "../assets/c.png"]
