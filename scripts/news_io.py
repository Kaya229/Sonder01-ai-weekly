"""Load data/news.json with consistent error handling (review, Discord, etc.)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
NEWS_JSON = BASE_DIR / "data" / "news.json"


def load_latest_week():
    if not NEWS_JSON.exists():
        print("ERROR: data/news.json not found", file=sys.stderr)
        sys.exit(1)
    with open(NEWS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)
    weeks = data.get("weeks", [])
    if not weeks:
        print("ERROR: no weeks in news.json", file=sys.stderr)
        sys.exit(1)
    return weeks[0]
