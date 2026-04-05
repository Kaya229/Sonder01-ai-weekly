"""
NSCo AI Weekly — Content generation script.
Uses Google Gemini API with optional Google Search grounding to gather and curate weekly AI news.
"""

import json
import os
import re
import sys
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError

from google import genai
from google.genai import types

from prompts import SYSTEM_PROMPT, NEWS_SEARCH_PROMPT

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash-preview")

JST = timezone(timedelta(hours=9))
BASE_DIR = Path(__file__).resolve().parent.parent
NEWS_JSON = BASE_DIR / "data" / "news.json"


def get_week_info():
    today = date.today()
    iso = today.isocalendar()
    year, week_num = iso[0], iso[1]

    monday = today - timedelta(days=today.weekday())
    sunday = monday + timedelta(days=6)

    date_range = f"{monday.strftime('%Y/%m/%d')}〜{sunday.strftime('%Y/%m/%d')}"
    current_week = f"W{week_num:02d} {year}"
    month_en = monday.strftime("%B")
    month_jp = f"{monday.month}月"
    year_str = str(year)

    return {
        "year": year,
        "week_num": week_num,
        "week_id": f"{year}-W{week_num:02d}",
        "monday": monday,
        "date_range": date_range,
        "current_week": current_week,
        "month": month_en,
        "month_jp": month_jp,
        "year_str": year_str,
    }


def build_prompt(week_info):
    return NEWS_SEARCH_PROMPT.format(
        date_range=week_info["date_range"],
        current_week=week_info["current_week"],
        month=week_info["month"],
        year=week_info["year_str"],
    )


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


def call_gemini(prompt: str) -> str:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("ERROR: GEMINI_API_KEY environment variable is not set.", file=sys.stderr)
        sys.exit(1)

    client = genai.Client(api_key=api_key)
    system_instruction = SYSTEM_PROMPT.strip()

    base_config = {
        "system_instruction": system_instruction,
        "max_output_tokens": 8192,
    }

    print(f"Calling Gemini API (model={GEMINI_MODEL}, Google Search grounding)...")

    grounding_tool = types.Tool(google_search=types.GoogleSearch())
    config = types.GenerateContentConfig(
        tools=[grounding_tool],
        **base_config,
    )
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=config,
        )
    except Exception as e:
        print(
            f"WARN: Gemini with Google Search failed ({e}); retrying without search tools.",
            file=sys.stderr,
        )
        config_plain = types.GenerateContentConfig(**base_config)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=config_plain,
        )

    text = _response_text(response)
    if not text:
        print("ERROR: Empty response from Gemini API.", file=sys.stderr)
        sys.exit(1)
    return text


def _normalize_model_text(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    return text


def _parse_week_json_from_text(text: str):
    """Parse the week payload object; tolerate leading prose before the first ``{``."""
    text = _normalize_model_text(text)
    decoder = json.JSONDecoder()
    start = text.find("{")
    if start == -1:
        return None
    try:
        obj, _end = decoder.raw_decode(text, start)
    except json.JSONDecodeError:
        return None
    if not isinstance(obj, dict):
        return None
    if "articles" not in obj and "hero_title" not in obj:
        return None
    return obj


def extract_json_from_text(text: str) -> dict:
    t = _normalize_model_text(text)
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    extracted = _parse_week_json_from_text(text)
    if extracted is not None:
        return extracted

    print("ERROR: Could not parse JSON from model response.", file=sys.stderr)
    print("Raw response content:", file=sys.stderr)
    print(text, file=sys.stderr)
    sys.exit(1)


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


def fetch_og_image(url):
    """Try to fetch the Open Graph image from a URL."""
    if not url or url == "#":
        return None
    try:
        req = Request(url, headers={"User-Agent": "Mozilla/5.0 NSCo-AI-Weekly/1.0"})
        with urlopen(req, timeout=8) as resp:
            html = resp.read(50000).decode("utf-8", errors="ignore")
        match = re.search(
            r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\']([^"\']+)["\']',
            html, re.IGNORECASE,
        )
        if not match:
            match = re.search(
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
                html, re.IGNORECASE,
            )
        if match:
            img_url = match.group(1)
            if img_url.startswith("//"):
                img_url = "https:" + img_url
            print(f"  OG image found for {url}")
            return img_url
    except (URLError, OSError, UnicodeDecodeError) as e:
        print(f"  Could not fetch OG image for {url}: {e}")
    return None


def main():
    week_info = get_week_info()
    print(f"Generating content for {week_info['week_id']} ({week_info['date_range']})")

    prompt = build_prompt(week_info)

    try:
        raw_text = call_gemini(prompt)
    except Exception as e:
        print(f"ERROR: Gemini API call failed: {e}", file=sys.stderr)
        sys.exit(1)

    content = extract_json_from_text(raw_text)

    published_at = datetime(
        week_info["monday"].year,
        week_info["monday"].month,
        week_info["monday"].day,
        8, 0, 0,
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

    for i, article in enumerate(content.get("articles", []), start=1):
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
