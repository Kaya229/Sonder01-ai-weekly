"""
Shared URL normalization and lightweight reachability checks (generate, build, article_pipeline).
"""

from __future__ import annotations

import re
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import Request, urlopen

UA = "Mozilla/5.0 NSCo-AI-Weekly/1.2 (+https://github.com/Kaya229/nsco-ai-weekly)"


def normalize_http_url(raw: str | None) -> str:
    """
    Force absolute http(s) URLs so href/src resolve correctly on subpath deploys.

    Host-only strings get https://. Site-relative paths (/) return '#' for article URLs.
    """
    if raw is None:
        return "#"
    u = str(raw).strip()
    if not u or u == "#":
        return "#"
    if (u.startswith('"') and u.endswith('"')) or (u.startswith("'") and u.endswith("'")):
        u = u[1:-1].strip()
    if u.startswith("//"):
        u = "https:" + u
    if not re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", u):
        if u.startswith("/"):
            return "#"
        host_candidate = u.split("/", 1)[0].split("?", 1)[0]
        if "." in host_candidate and " " not in host_candidate and ".." not in host_candidate:
            u = "https://" + u
        else:
            return "#"
    try:
        parts = urlsplit(u)
        if not parts.netloc:
            return "#"
        scheme = (parts.scheme or "https").lower()
        if scheme not in ("http", "https"):
            return "#"
        netloc = parts.netloc.lower()
        u = urlunsplit((scheme, netloc, parts.path, parts.query, parts.fragment))
    except (ValueError, TypeError):
        return "#"
    return u


def url_is_reachable(url: str, timeout: float = 16.0) -> bool:
    """
    Return True if the URL responds with an HTTP success (after redirects).

    Uses a tiny GET read — some hosts reject HEAD; full read avoided for bandwidth.
    """
    u = normalize_http_url(url)
    if u == "#":
        return False
    req = Request(u, headers={"User-Agent": UA})
    try:
        with urlopen(req, timeout=timeout) as resp:
            code = getattr(resp, "status", None) or resp.getcode()
            if code is None:
                return False
            c = int(code)
            if c >= 400:
                return False
            _ = resp.read(2048)
            return True
    except HTTPError as e:
        code = int(e.code)
        return 200 <= code < 400
    except (URLError, OSError, ValueError):
        return False
