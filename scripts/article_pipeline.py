"""
Shared logic for weekly generation: model JSON parsing, article filtering, OG images.

Keeps generate.py as orchestration only; review.py imports MIN_WEEK_ARTICLES for alignment.
"""

from __future__ import annotations

import json
import os
import re
import sys
from datetime import date, datetime
from urllib.error import URLError
from urllib.request import Request, urlopen

from link_utils import normalize_http_url, url_is_reachable
from news_sources import is_allowed_source_url

# GitHub-hosted runners are often blocked by news sites; default off in CI.
VERIFY_ARTICLE_URLS = os.environ.get("NSCO_VERIFY_ARTICLE_URLS", "").lower() in (
    "1",
    "true",
    "yes",
)

# After allowlist / date / optional HTTP checks (same default as quality review minimum).
MIN_WEEK_ARTICLES = int(os.environ.get("NSCO_MIN_ARTICLES", "4"))

_PATH_YEAR_PATTERNS = (
    r"techcrunch\.com/(\d{4})/",
    r"ainow\.(?:ai|jp)/(\d{4})/",
    r"ledge\.ai/(\d{4})/",
)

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


def _die_json_parse(text: str) -> None:
    print("ERROR: Could not parse JSON from model response.", file=sys.stderr)
    print("Raw response content:", file=sys.stderr)
    print(text, file=sys.stderr)
    sys.exit(1)


def strip_markdown_fence(text: str) -> str:
    t = text.strip()
    if not t.startswith("```"):
        return t
    lines = t.split("\n")[1:]
    if lines and lines[-1].strip() == "```":
        lines = lines[:-1]
    return "\n".join(lines).strip()


def parse_model_week_json(text: str) -> dict:
    """Parse week payload from Gemini output; tolerate fences and leading prose."""
    t = strip_markdown_fence(text)
    try:
        obj = json.loads(t)
        if isinstance(obj, dict) and ("articles" in obj or "hero_title" in obj):
            return obj
    except json.JSONDecodeError:
        pass

    start = t.find("{")
    if start < 0:
        _die_json_parse(t)

    try:
        obj, _ = json.JSONDecoder().raw_decode(t, start)
    except json.JSONDecodeError:
        _die_json_parse(t)

    if not isinstance(obj, dict) or ("articles" not in obj and "hero_title" not in obj):
        _die_json_parse(t)
    return obj


def parse_published_date(raw) -> date | None:
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    for fmt in ("%Y.%m.%d", "%Y-%m-%d", "%Y/%m/%d"):
        try:
            return datetime.strptime(s, fmt).date()
        except ValueError:
            continue
    return None


def obvious_path_year_in_url(url: str) -> int | None:
    u = url.lower()
    for pattern in _PATH_YEAR_PATTERNS:
        m = re.search(pattern, u)
        if m:
            return int(m.group(1))
    return None


def filter_and_validate_articles(articles: list, week_info: dict) -> list:
    """Allowlist, rolling date window, path-year sanity, optional HTTP GET check."""
    rolling_start = week_info["rolling_start"]
    rolling_end = week_info["rolling_end"]
    today = week_info["today"]

    kept: list[dict] = []
    for article in articles:
        if not isinstance(article, dict):
            continue
        raw_url = article.get("source_url", "") or ""
        norm = normalize_http_url(raw_url)
        if norm == "#":
            print(f"WARN: skip (bad URL): {raw_url!r}", file=sys.stderr)
            continue
        if not is_allowed_source_url(norm):
            print(f"WARN: skip (domain not allowed): {raw_url!r}", file=sys.stderr)
            continue
        pub = parse_published_date(article.get("published_date"))
        if pub is not None and (pub < rolling_start or pub > rolling_end):
            print(
                f"WARN: skip (published_date out of 7d window {rolling_start}..{rolling_end}): "
                f"{article.get('title', '')[:40]!r} ({pub})",
                file=sys.stderr,
            )
            continue
        path_y = obvious_path_year_in_url(norm)
        if pub is None:
            if path_y is not None and path_y < today.year:
                print(
                    f"WARN: skip (URL path year looks stale vs {today.year}, no published_date): {norm}",
                    file=sys.stderr,
                )
                continue
        elif path_y is not None and path_y < pub.year:
            print(
                f"WARN: skip (URL path year {path_y} vs published_date year {pub.year}): {norm}",
                file=sys.stderr,
            )
            continue
        if VERIFY_ARTICLE_URLS and not url_is_reachable(norm):
            print(f"WARN: skip (URL not reachable): {norm}", file=sys.stderr)
            continue
        article["source_url"] = norm
        kept.append(article)

    if len(kept) < MIN_WEEK_ARTICLES:
        print(
            f"ERROR: only {len(kept)} articles passed checks "
            f"(need >= {MIN_WEEK_ARTICLES}; override with NSCO_MIN_ARTICLES). "
            "Retry the workflow or widen the model output (see prompts).",
            file=sys.stderr,
        )
        sys.exit(1)

    preferred_idx = next((i for i, a in enumerate(kept) if a.get("featured")), 0)
    for i, a in enumerate(kept):
        a["featured"] = i == preferred_idx
    return kept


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
