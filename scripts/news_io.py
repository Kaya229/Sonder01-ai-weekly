"""Load data/news.json with consistent error handling (review, Discord, etc.)."""

from __future__ import annotations

import json
import sys

from paths import NEWS_JSON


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
