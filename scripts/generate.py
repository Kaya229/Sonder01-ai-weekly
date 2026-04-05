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

from link_utils import normalize_http_url, url_is_reachable
from news_sources import is_allowed_source_url
from prompts import SYSTEM_PROMPT, NEWS_SEARCH_PROMPT

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3-flash-preview")

# GitHub-hosted runners are often blocked by news sites; default off in CI.
VERIFY_ARTICLE_URLS = os.environ.get("NSCO_VERIFY_ARTICLE_URLS", "").lower() in (
    "1",
    "true",
    "yes",
)

# After allowlist / date / optional HTTP checks, require at least this many (CI may drop 1–2 URLs).
MIN_ARTICLES_AFTER_FILTER = int(os.environ.get("NSCO_MIN_ARTICLES", "4"))

JST = timezone(timedelta(hours=9))
BASE_DIR = Path(__file__).resolve().parent.parent
NEWS_JSON = BASE_DIR / "data" / "news.json"


def get_week_info():
    """Use JST calendar date (GitHub Actions runs in UTC; avoid off-by-one week near midnight)."""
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
    """Year segment in URL path for hosts that encode calendar year (TechCrunch, AINOW, Ledge)."""
    u = url.lower()
    for pattern in (
        r"techcrunch\.com/(\d{4})/",
        r"ainow\.(?:ai|jp)/(\d{4})/",
        r"ledge\.ai/(\d{4})/",
    ):
        m = re.search(pattern, u)
        if m:
            return int(m.group(1))
    return None


def filter_and_validate_articles(articles: list, week_info: dict) -> list:
    """Drop disallowed hosts, optional HTTP reachability, stale path years, and bad date window."""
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

    if len(kept) < MIN_ARTICLES_AFTER_FILTER:
        print(
            f"ERROR: only {len(kept)} articles passed checks "
            f"(need >= {MIN_ARTICLES_AFTER_FILTER}; override with NSCO_MIN_ARTICLES). "
            "Retry the workflow or widen the model output (see prompts).",
            file=sys.stderr,
        )
        sys.exit(1)

    # Exactly one featured: prefer model's featured among kept order
    preferred_idx = next((i for i, a in enumerate(kept) if a.get("featured")), 0)
    for i, a in enumerate(kept):
        a["featured"] = i == preferred_idx
    return kept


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
            html,
            re.IGNORECASE,
        )
        if not match:
            match = re.search(
                r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+property=["\']og:image["\']',
                html,
                re.IGNORECASE,
            )
        if match:
            img_url = match.group(1)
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


def main():
    week_info = get_week_info()
    print(f"Generating content for {week_info['week_id']} ({week_info['date_range']})")
    print(
        f"JST rolling window: {week_info['rolling_start_iso']} .. {week_info['rolling_end_iso']}",
        file=sys.stderr,
    )
    print(
        f"NSCO_VERIFY_ARTICLE_URLS={VERIFY_ARTICLE_URLS} (set 1/true to require HTTP checks)",
        file=sys.stderr,
    )

    prompt = build_prompt(week_info)
    system_instruction = build_system_instruction(week_info)

    try:
        raw_text = call_gemini(prompt, system_instruction)
    except Exception as e:
        print(f"ERROR: Gemini API call failed: {e}", file=sys.stderr)
        sys.exit(1)

    content = extract_json_from_text(raw_text)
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
