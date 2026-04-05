"""
Allowed news origins for NSCo AI Weekly.

Articles must cite reporting hosted on one of these hostnames (see is_allowed_source_url).
Domestic + overseas list agreed for curation (prompts + review enforcement).
"""

from urllib.parse import urlparse

# Hostname suffixes (lowercase). Subdomains match via endswith("." + suffix) or equality.
ALLOWED_SOURCE_HOST_SUFFIXES: tuple[str, ...] = (
    # 国内 — AINOW（公式が ainow.jp / ainow.ai の両方で配信される場合がある）
    "ainow.jp",
    "ainow.ai",
    # ITmedia NEWS（AI+ など同サイト内の記事）
    "itmedia.co.jp",
    "ledge.ai",
    "zenn.dev",
    "yoshikazunomori.com",
    # 海外
    "therundown.ai",
    "arxiv.org",
    "huggingface.co",
    "techcrunch.com",
)


def _normalize_host(netloc: str) -> str:
    host = netloc.lower().split("@")[-1]
    if host.startswith("www."):
        host = host[4:]
    if ":" in host:
        host = host.split(":", 1)[0]
    return host


def is_allowed_source_url(url: str) -> bool:
    if not url or not isinstance(url, str):
        return False
    if not url.startswith(("http://", "https://")):
        return False
    try:
        parsed = urlparse(url)
    except ValueError:
        return False
    host = _normalize_host(parsed.netloc or "")
    if not host:
        return False
    for suffix in ALLOWED_SOURCE_HOST_SUFFIXES:
        if host == suffix or host.endswith("." + suffix):
            return True
    return False


def allowed_sources_markdown() -> str:
    """Short list for embedding in LLM prompts."""
    return "\n".join(
        [
            "- **AINOW** — `ainow.jp` / `ainow.ai`",
            "- **ITmedia NEWS（AI+ 等）** — `itmedia.co.jp`",
            "- **Ledge.ai** — `ledge.ai`",
            "- **Zenn（AI トピック）** — `zenn.dev`",
            "- **yoshikazunomori.com**",
            "- **The Rundown AI** — `therundown.ai`",
            "- **arXiv（CS / AI 等）** — `arxiv.org`",
            "- **Hugging Face（Papers / Blog 等）** — `huggingface.co`",
            "- **TechCrunch（AI カテゴリ）** — `techcrunch.com`",
        ]
    )
