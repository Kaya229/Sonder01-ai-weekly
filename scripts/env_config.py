"""Environment-driven flags shared by generate, filters, and review."""

from __future__ import annotations

import os

# HTTP reachability check for article URLs.
# Default ON — set NSCO_VERIFY_ARTICLE_URLS=0 to disable (e.g. if CI runners are blocked).
VERIFY_ARTICLE_URLS = os.environ.get("NSCO_VERIFY_ARTICLE_URLS", "1").lower() not in (
    "0",
    "false",
    "no",
)

# After allowlist / date / optional HTTP checks (same default as quality review minimum).
MIN_WEEK_ARTICLES = int(os.environ.get("NSCO_MIN_ARTICLES", "5"))

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash-preview")
