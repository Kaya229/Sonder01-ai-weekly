"""Read/write data/news.json for generate.py (lenient load + backup on corruption)."""

from __future__ import annotations

import json
import shutil
import sys

from paths import NEWS_JSON


def load_news_json() -> dict:
    if not NEWS_JSON.exists():
        return {"weeks": []}

    try:
        with open(NEWS_JSON, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "weeks" not in data:
            raise ValueError("Missing 'weeks' key")
        return data
    except (json.JSONDecodeError, ValueError) as e:
        print(f"WARNING: news.json is malformed ({e}). Backing up and creating fresh.", file=sys.stderr)
        backup_path = NEWS_JSON.with_suffix(".json.bak")
        shutil.copy2(NEWS_JSON, backup_path)
        return {"weeks": []}


def ensure_news_parent() -> None:
    NEWS_JSON.parent.mkdir(parents=True, exist_ok=True)


def write_news_json(data: dict) -> None:
    ensure_news_parent()
    with open(NEWS_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
