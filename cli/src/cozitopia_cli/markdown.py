import re

MERMAID_BLOCK = re.compile(r"^```mermaid[ \t]*\r?\n(.*?)^```[ \t]*$", re.M | re.S)
IMAGE_LINK = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REMOTE_LINK = re.compile(r"^[a-z][a-z0-9+.-]*:", re.I)


def mermaid_blocks(body: str) -> list[str]:
    return MERMAID_BLOCK.findall(body)


def mermaid_asset_name(index: int) -> str:
    return f"mermaid-{index}.svg"


def image_links(body: str) -> list[str]:
    links = (link for link in IMAGE_LINK.findall(body) if not REMOTE_LINK.match(link))
    return list(dict.fromkeys(links))
