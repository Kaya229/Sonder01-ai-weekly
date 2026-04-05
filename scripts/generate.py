"""
NSCo AI Weekly — Content generation script.
Uses Google Gemini API with optional Google Search grounding to gather and curate weekly AI news.
"""

import sys
from datetime import datetime

from article_pipeline import (
    MIN_WEEK_ARTICLES,
    VERIFY_ARTICLE_URLS,
    fetch_og_image,
    filter_and_validate_articles,
    parse_model_week_json,
)
from gemini_client import call_gemini
from news_store import load_news_json, write_news_json
from paths import NEWS_JSON
from prompt_build import build_prompt, build_system_instruction
from week_calendar import JST, get_week_info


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

    write_news_json(data)

    n_articles = len(week_obj["articles"])
    print(f"Successfully generated {week_info['week_id']} with {n_articles} articles.")
    print(f"Data saved to {NEWS_JSON}")


if __name__ == "__main__":
    main()
