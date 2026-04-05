"""Repository root paths used by scripts (single source of truth)."""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
NEWS_JSON = BASE_DIR / "data" / "news.json"
INDEX_HTML = BASE_DIR / "index.html"
