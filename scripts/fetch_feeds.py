"""Fetch recent articles from allowed news sources via RSS/Atom feeds.

Returns a list of {title, url, published, source_name} dicts with *real* URLs,
which are then fed to Gemini for curation (instead of letting Gemini hallucinate URLs).
"""

from __future__ import annotations

import re
import sys
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone
from typing import List, TypedDict
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit, urlunsplit
from urllib.request import Request, urlopen

JST = timezone(timedelta(hours=9))

# ── Feed registry ────────────────────────────────────────────────────────
# Each entry: (feed_url, source_name, optional category filter regex)

FEEDS: list[tuple[str, str, str | None]] = [
    # 国内
    ("https://rss.itmedia.co.jp/rss/2.0/aiplus.xml", "ITmedia AI+", None),
    ("https://rss.itmedia.co.jp/rss/2.0/news_bursts.xml", "ITmedia NEWS", r"(?i)AI|人工知能|LLM|生成|GPT|機械学習"),
    ("https://ledge.ai/feed", "Ledge.ai", None),
    ("https://ainow.ai/feed/", "AINOW", None),
    # 海外
    ("https://techcrunch.com/category/artificial-intelligence/feed/", "TechCrunch", None),
    ("https://huggingface.co/blog/feed.xml", "Hugging Face", None),
    # Zenn (topic feed)
    ("https://zenn.dev/topics/ai/feed", "Zenn", None),
    ("https://zenn.dev/topics/llm/feed", "Zenn", None),
    ("https://zenn.dev/topics/生成ai/feed", "Zenn", None),
    # arXiv — CS.AI recent RSS
    ("https://rss.arxiv.org/rss/cs.AI", "arXiv", None),
    # The Rundown AI (no standard RSS; skip for now)
]

UA = "Mozilla/5.0 NSCo-AI-Weekly/1.2 (+https://github.com/Kaya229/nsco-ai-weekly)"


class FeedArticle(TypedDict):
    title: str
    url: str
    published: str  # ISO date string YYYY-MM-DD
    source_name: str


def _parse_date(raw: str | None) -> date | None:
    """Best-effort date parsing for RSS pubDate / Atom updated."""
    if not raw:
        return None
    raw = raw.strip()
    # RFC 2822 style: "Mon, 06 Apr 2026 14:25:00 +0900"
    for fmt in (
        "%a, %d %b %Y %H:%M:%S %z",
        "%a, %d %b %Y %H:%M:%S %Z",
        "%Y-%m-%dT%H:%M:%S%z",
        "%Y-%m-%dT%H:%M:%SZ",
        "%Y-%m-%d",
    ):
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    # Fallback: extract YYYY-MM-DD
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", raw)
    if m:
        return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    return None


def _encode_url(url: str) -> str:
    """Percent-encode non-ASCII characters in URL path for urllib."""
    parts = urlsplit(url)
    encoded_path = quote(parts.path, safe="/:@!$&'()*+,;=-._~")
    return urlunsplit((parts.scheme, parts.netloc, encoded_path, parts.query, parts.fragment))


def _fetch_xml(url: str, timeout: float = 15.0) -> ET.Element | None:
    url = _encode_url(url)
    req = Request(url, headers={"User-Agent": UA})
    try:
        with urlopen(req, timeout=timeout) as resp:
            data = resp.read(512_000)  # 512 KB cap
        return ET.fromstring(data)
    except (HTTPError, URLError, OSError, ET.ParseError) as e:
        print(f"  WARN: feed fetch failed {url}: {e}", file=sys.stderr)
        return None


def _items_from_rss(root: ET.Element) -> list[tuple[str, str, str | None]]:
    """Return [(title, link, pubDate)] from RSS 2.0."""
    items = []
    for item in root.iter("item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = item.findtext("pubDate") or item.findtext("dc:date")
        if title and link:
            items.append((title, link, pub))
    return items


def _items_from_atom(root: ET.Element) -> list[tuple[str, str, str | None]]:
    """Return [(title, link, updated)] from Atom."""
    ns = {"a": "http://www.w3.org/2005/Atom"}
    items = []
    for entry in root.findall("a:entry", ns):
        title = (entry.findtext("a:title", namespaces=ns) or "").strip()
        link_el = entry.find("a:link[@rel='alternate']", ns) or entry.find("a:link", ns)
        link = (link_el.get("href", "") if link_el is not None else "").strip()
        updated = entry.findtext("a:updated", namespaces=ns) or entry.findtext(
            "a:published", namespaces=ns
        )
        if title and link:
            items.append((title, link, updated))
    return items


def fetch_recent_articles(
    rolling_start: date,
    rolling_end: date,
    max_per_feed: int = 15,
) -> list[FeedArticle]:
    """Fetch articles from all feeds, filtered to the rolling 7-day window."""
    all_articles: list[FeedArticle] = []
    seen_urls: set[str] = set()

    for feed_url, source_name, category_re in FEEDS:
        print(f"  Fetching feed: {source_name} ({feed_url[:60]}…)", file=sys.stderr)
        root = _fetch_xml(feed_url)
        if root is None:
            continue

        # Detect RSS vs Atom
        tag = root.tag.lower()
        if "feed" in tag:
            raw_items = _items_from_atom(root)
        else:
            raw_items = _items_from_rss(root)

        count = 0
        for title, link, pub_raw in raw_items:
            if count >= max_per_feed:
                break
            # Category filter
            if category_re and not re.search(category_re, title):
                continue
            pub = _parse_date(pub_raw)
            # Allow articles without parseable dates (will be filtered later)
            if pub is not None and (pub < rolling_start or pub > rolling_end):
                continue
            # Dedupe by URL
            norm_url = link.split("?")[0].rstrip("/").lower()
            if norm_url in seen_urls:
                continue
            seen_urls.add(norm_url)
            all_articles.append(
                FeedArticle(
                    title=title,
                    url=link,
                    published=pub.isoformat() if pub else "",
                    source_name=source_name,
                )
            )
            count += 1

    print(f"  Total feed articles in window: {len(all_articles)}", file=sys.stderr)
    return all_articles


def format_articles_for_prompt(articles: list[FeedArticle]) -> str:
    """Format feed articles as a numbered list for the Gemini curation prompt."""
    if not articles:
        return "(フィード記事が取得できませんでした)"
    lines = []
    for i, a in enumerate(articles, 1):
        date_str = a["published"] or "日付不明"
        lines.append(f"{i}. [{a['source_name']}] {a['title']}")
        lines.append(f"   URL: {a['url']}")
        lines.append(f"   公開日: {date_str}")
        lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    # Quick test
    today = datetime.now(JST).date()
    start = today - timedelta(days=6)
    articles = fetch_recent_articles(start, today)
    print(f"\n=== {len(articles)} articles found ===\n")
    print(format_articles_for_prompt(articles[:20]))
