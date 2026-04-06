"""
NSCo AI Weekly — Content generation script.

Two-pass architecture:
  Pass 1: fetch_feeds.py collects real article URLs from RSS feeds
  Pass 2: Gemini curates and summarises from that verified list
"""

from __future__ import annotations

import sys
from datetime import datetime

from article_pipeline import (
    MIN_WEEK_ARTICLES,
    VERIFY_ARTICLE_URLS,
    fetch_og_image,
    filter_and_validate_articles,
    parse_model_week_json,
)
from fetch_feeds import fetch_recent_articles, format_articles_for_prompt
from gemini_client import call_gemini
from news_store import load_news_json, write_news_json
from paths import NEWS_JSON
from prompt_build import build_curation_prompt, build_system_instruction
from week_calendar import JST, get_week_info


def main():
    week_info = get_week_info()
    print(f"Generating content for {week_info['week_id']} ({week_info['date_range']})")
    print(
        f"JST rolling window: {week_info['rolling_start_iso']} .. {week_info['rolling_end_iso']}",
        file=sys.stderr,
    )
    print(
        f"NSCO_VERIFY_ARTICLE_URLS={VERIFY_ARTICLE_URLS}; "
        f"NSCO_MIN_ARTICLES={MIN_WEEK_ARTICLES}",
        file=sys.stderr,
    )

    # ── Pass 1: Collect real articles from RSS feeds ──
    print("Pass 1: Fetching articles from RSS feeds...", file=sys.stderr)
    feed_articles = fetch_recent_articles(
        rolling_start=week_info["rolling_start"],
        rolling_end=week_info["rolling_end"],
    )
    if len(feed_articles) < MIN_WEEK_ARTICLES:
        print(
            f"ERROR: only {len(feed_articles)} feed articles found "
            f"(need >= {MIN_WEEK_ARTICLES}). Check RSS feeds or widen the date window.",
            file=sys.stderr,
        )
        sys.exit(1)

    # Limit to 40 articles to stay within token budget
    feed_text = format_articles_for_prompt(feed_articles[:40])
    # Collect feed URLs as the ground-truth set for validation
    feed_urls = [a["url"] for a in feed_articles]

    # ── Pass 2: Ask Gemini to curate from real articles ──
    print("Pass 2: Asking Gemini to curate from feed articles...", file=sys.stderr)
    prompt = build_curation_prompt(week_info, feed_text)
    system_instruction = build_system_instruction(week_info)

    try:
        result = call_gemini(prompt, system_instruction)
    except Exception as e:
        print(f"ERROR: Gemini API call failed: {e}", file=sys.stderr)
        sys.exit(1)

    content = parse_model_week_json(result.text)
    articles_in = content.get("articles", [])
    if not isinstance(articles_in, list):
        print("ERROR: articles is not a list.", file=sys.stderr)
        sys.exit(1)

    # Validate that model-selected URLs actually exist in our feed
    for article in articles_in:
        model_url = article.get("source_url", "")
        # Check if URL is from our feed (exact or close match)
        matched = _find_feed_url(model_url, feed_urls)
        if matched:
            if matched != model_url:
                print(
                    f"URL corrected: {model_url!r} → {matched!r} (feed match)",
                    file=sys.stderr,
                )
            article["source_url"] = matched
        else:
            print(f"WARN: URL not in feed: {model_url!r}", file=sys.stderr)

    articles = filter_and_validate_articles(articles_in, week_info, feed_urls)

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


def _find_feed_url(model_url: str, feed_urls: list[str]) -> str | None:
    """Find the feed URL that best matches a model-generated URL."""
    if not model_url:
        return None
    # Normalize for comparison
    norm = model_url.rstrip("/").lower().split("?")[0]
    for fu in feed_urls:
        fu_norm = fu.rstrip("/").lower().split("?")[0]
        if norm == fu_norm:
            return fu
        # Allow minor differences (http vs https, www prefix)
        if norm.replace("http://", "https://").replace("www.", "") == \
           fu_norm.replace("http://", "https://").replace("www.", ""):
            return fu
    return None


if __name__ == "__main__":
    main()
