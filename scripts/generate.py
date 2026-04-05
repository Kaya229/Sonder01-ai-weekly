"""
NSCo AI Weekly — Content generation script.
Uses Google Gemini API with optional Google Search grounding to gather and curate weekly AI news.
"""

import json
import os
import sys
import shutil
from datetime import datetime, timedelta, timezone
from pathlib import Path

from google import genai
from google.genai import types

from article_pipeline import (
    MIN_WEEK_ARTICLES,
    VERIFY_ARTICLE_URLS,
    fetch_og_image,
    filter_and_validate_articles,
    parse_model_week_json,
)
from prompts import SYSTEM_PROMPT, NEWS_SEARCH_PROMPT

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash-preview")

JST = timezone(timedelta(hours=9))
BASE_DIR = Path(__file__).resolve().parent.parent
NEWS_JSON = BASE_DIR / "data" / "news.json"


def get_week_info():
    """JST calendar date (GitHub Actions runs in UTC; avoid off-by-one near midnight)."""
    today_jst = datetime.now(JST).date()
    iso = today_jst.isocalendar()
    year, week_num = iso[0], iso[1]

    monday = today_jst - timedelta(days=today_jst.weekday())
    sunday = monday + timedelta(days=6)

    rolling_end = today_jst
    rolling_start = today_jst - timedelta(days=6)

    date_range = f"{monday.strftime('%Y/%m/%d')}〜{sunday.strftime('%Y/%m/%d')}"
    current_week = f"W{week_num:02d} {year}"
    month_en = monday.strftime("%B")
    month_jp = f"{monday.month}月"
    year_str = str(today_jst.year)
    rolling_range_jp = (
        f"{rolling_start.strftime('%Y年%m月%d日')}〜{rolling_end.strftime('%Y年%m月%d日')}"
    )

    return {
        "today": today_jst,
        "year": year,
        "week_num": week_num,
        "week_id": f"{year}-W{week_num:02d}",
        "monday": monday,
        "date_range": date_range,
        "current_week": current_week,
        "month": month_en,
        "month_jp": month_jp,
        "year_str": year_str,
        "today_jst_iso": today_jst.isoformat(),
        "rolling_start": rolling_start,
        "rolling_end": rolling_end,
        "rolling_start_iso": rolling_start.isoformat(),
        "rolling_end_iso": rolling_end.isoformat(),
        "rolling_range_jp": rolling_range_jp,
        "current_year": str(today_jst.year),
    }


def build_prompt(week_info):
    return NEWS_SEARCH_PROMPT.format(
        date_range=week_info["date_range"],
        current_week=week_info["current_week"],
        month=week_info["month"],
        year=week_info["year_str"],
        today_jst_iso=week_info["today_jst_iso"],
        rolling_start_iso=week_info["rolling_start_iso"],
        rolling_end_iso=week_info["rolling_end_iso"],
        rolling_range_jp=week_info["rolling_range_jp"],
        current_year=week_info["current_year"],
    )


def build_system_instruction(week_info) -> str:
    anchor = (
        f"\n\n【現在日時アンカー（JST）】\n"
        f"- 今日は {week_info['today_jst_iso']} です。\n"
        f"- 採用する記事の公開日は原則 {week_info['rolling_start_iso']}〜{week_info['rolling_end_iso']} "
        f"（{week_info['rolling_range_jp']}）に収めてください。\n"
        f"- いまは {week_info['current_year']} 年です。過去の例示（例: 2025年固定）に置き換えないでください。\n"
    )
    return SYSTEM_PROMPT.strip() + anchor


def _response_text(response) -> str:
    text = getattr(response, "text", None)
    if text and text.strip():
        return text
    candidates = getattr(response, "candidates", None) or []
    parts_out = []
    for c in candidates:
        content = getattr(c, "content", None)
        if not content:
            continue
        for p in getattr(content, "parts", None) or []:
            t = getattr(p, "text", None)
            if t:
                parts_out.append(t)
    return "\n".join(parts_out).strip()


def call_gemini(prompt: str, system_instruction: str) -> str:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    base_config = {
        "system_instruction": system_instruction,
        "max_output_tokens": 8192,
    }

    print(f"Calling Gemini API (model={GEMINI_MODEL}, Google Search grounding)...")

    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                tools=[types.Tool(google_search=types.GoogleSearch())],
                **base_config,
            ),
        )
    except Exception as e:
        print(
            f"WARN: Gemini with Google Search failed ({e}); retrying without search tools.",
            file=sys.stderr,
        )
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(**base_config),
        )

    text = _response_text(response)
    if not text:
        print("ERROR: Empty response from Gemini API.", file=sys.stderr)
        sys.exit(1)
    return text


def load_news_json():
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


def main():
    week_info = get_week_info()
    print(f"Generating content for {week_info['week_id']} ({week_info['date_range']})")
    print(
        f"JST rolling window: {week_info['rolling_start_iso']} .. {week_info['rolling_end_iso']}",
        file=sys.stderr,
    )
    print(
        f"NSCO_VERIFY_ARTICLE_URLS={VERIFY_ARTICLE_URLS} (set 1/true to require HTTP checks); "
        f"NSCO_MIN_ARTICLES={MIN_WEEK_ARTICLES}",
        file=sys.stderr,
    )

    try:
        raw_text = call_gemini(build_prompt(week_info), build_system_instruction(week_info))
    except Exception as e:
        print(f"ERROR: Gemini API call failed: {e}", file=sys.stderr)
        sys.exit(1)

    content = parse_model_week_json(raw_text)
    articles_in = content.get("articles", [])
    if not isinstance(articles_in, list):
        print("ERROR: articles is not a list.", file=sys.stderr)
        sys.exit(1)

    articles = filter_and_validate_articles(articles_in, week_info)

    published_at = datetime(
        week_info["monday"].year,
        week_info["monday"].month,
        week_info["monday"].day,
        8,
        0,
        0,
        tzinfo=JST,
    ).isoformat()

    week_obj = {
        "id": week_info["week_id"],
        "published_at": published_at,
        "label": content.get("week_label", week_info["date_range"]),
        "hero_title": content.get("hero_title", "今週のAIニュース"),
        "summary": content.get("summary", ""),
        "articles": [],
    }

    for i, article in enumerate(articles, start=1):
        article["id"] = f"{week_info['week_id']}-{i:03d}"
        if not article.get("image_url"):
            og_img = fetch_og_image(article.get("source_url", ""))
            if og_img:
                article["image_url"] = og_img
        week_obj["articles"].append(article)

    data = load_news_json()
    wid = week_info["week_id"]
    data["weeks"] = [w for w in data["weeks"] if w.get("id") != wid]
    data["weeks"].insert(0, week_obj)

    NEWS_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(NEWS_JSON, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    n_articles = len(week_obj["articles"])
    print(f"Successfully generated {week_info['week_id']} with {n_articles} articles.")
    print(f"Data saved to {NEWS_JSON}")


if __name__ == "__main__":
    main()
