"""Fetch Open Graph image URL for an article page."""

from __future__ import annotations

import re
import sys
from urllib.error import URLError
from urllib.request import Request, urlopen

from env_config import VERIFY_ARTICLE_URLS
from link_utils import normalize_http_url, url_is_reachable

_OG_IMAGE_RES = (
    re.compile(
        r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
        re.IGNORECASE,
    ),
    re.compile(
        r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
        re.IGNORECASE,
    ),
)


def fetch_og_image(url: str) -> str | None:
    if not url or url == "#":
        return None
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 NSCo-AI-Weekly/1.0"})
        with urlopen(req, timeout=8) as resp:
            html = resp.read(50000).decode("utf-8", errors="ignore")
        img_url = None
        for cre in _OG_IMAGE_RES:
            m = cre.search(html)
            if m:
                img_url = m.group(1)
                break
        if not img_url:
            return None
        if img_url.startswith("//"):
            img_url = "https:" + img_url
        img_norm = normalize_http_url(img_url)
        if img_norm == "#":
            return None
        if not VERIFY_ARTICLE_URLS or url_is_reachable(img_norm, timeout=12.0):
            print(f"  OG image OK for {url}")
            return img_norm
        print(f"  OG image unreachable, skipping for {url}", file=sys.stderr)
    except (URLError, OSError, UnicodeDecodeError) as e:
        print(f"  Could not fetch OG image for {url}: {e}")
    return None
