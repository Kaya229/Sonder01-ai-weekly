"""Environment-driven flags shared by generate, filters, and review."""

from __future__ import annotations

import os

# GitHub-hosted runners are often blocked by news sites; default off in CI.
VERIFY_ARTICLE_URLS = os.environ.get("NSCO_VERIFY_ARTICLE_URLS", "").lower() in (
    "1",
    "true",
    "yes",
)

# After allowlist / date / optional HTTP checks (same default as quality review minimum).
MIN_WEEK_ARTICLES = int(os.environ.get("NSCO_MIN_ARTICLES", "4"))

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash-preview")

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash-preview")
