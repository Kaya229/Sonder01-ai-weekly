"""Normalize and validate model-produced articles before writing news.json."""

from __future__ import annotations

import re
import sys
from datetime import date, datetime

from env_config import MIN_WEEK_ARTICLES, VERIFY_ARTICLE_URLS
from link_utils import normalize_http_url, url_is_reachable
from news_sources import is_allowed_source_url
from week_calendar import WeekInfo

_PATH_YEAR_PATTERNS = (
    r"techcrunch\.com/(\d{4})/",
    r"ainow\.(?:ai|jp)/(\d{4})/",
    r"ledge\.ai/(\d{4})/",
)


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


def _url_in_grounding(url: str, grounding_urls: list[str]) -> bool:
    """Check if a URL (or a close variant) appears in grounding results."""
    if not grounding_urls:
        return False
    norm = normalize_http_url(url)
    for g in grounding_urls:
        g_norm = normalize_http_url(g)
        if g_norm == "#":
            continue
        # Exact match or one is a prefix of the other (trailing slash, query params)
        if norm == g_norm:
            return True
        if norm.startswith(g_norm.rstrip("/")) or g_norm.startswith(norm.rstrip("/")):
            return True
    return False


def filter_and_validate_articles(
    articles: list, week_info: WeekInfo, grounding_urls: list[str] | None = None
) -> list:
    """Allowlist, rolling date window, path-year sanity, grounding match, HTTP reachability."""
    rolling_start = week_info["rolling_start"]
    rolling_end = week_info["rolling_end"]
    today = week_info["today"]
    grounding_urls = grounding_urls or []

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

        # Grounding-backed validation: trust grounding URLs, HTTP-check others
        is_grounded = _url_in_grounding(norm, grounding_urls)
        if is_grounded:
            print(f"  ✓ grounding-verified: {norm}", file=sys.stderr)
        elif VERIFY_ARTICLE_URLS:
            if not url_is_reachable(norm):
                print(f"WARN: skip (URL not reachable & not in grounding): {norm}", file=sys.stderr)
                continue
            print(f"  ✓ HTTP-verified: {norm}", file=sys.stderr)
        else:
            print(
                f"  ? unverified (not in grounding, HTTP check disabled): {norm}",
                file=sys.stderr,
            )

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
