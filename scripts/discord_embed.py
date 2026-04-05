"""
Build a Discord webhook JSON payload for NSCo AI Weekly CI notifications.
Reads data/news.json and environment variables set by GitHub Actions.

Env (required for rich links):
  GITHUB_REPOSITORY     e.g. Kaya229/nsco-ai-weekly
  GITHUB_SERVER_URL     e.g. https://github.com
  GITHUB_RUN_ID
  GITHUB_RUN_NUMBER
  NOTIFY_WEEK_ID        e.g. 2026-W14
  NOTIFY_PR_URL         Pull request HTML URL (optional)
  NOTIFY_BRANCH         e.g. weekly/2026-W14

Env (optional):
  SITE_URL              GitHub Pages root (default: https://kaya229.github.io/nsco-ai-weekly)
"""

from __future__ import annotations

import json
import os
import sys
import urllib.parse
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
NEWS_JSON = BASE_DIR / "data" / "news.json"

DEFAULT_SITE = "https://kaya229.github.io/nsco-ai-weekly"
COLOR_OK = 0x43B581
COLOR_WARN = 0xFAA61A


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


def truncate(s: str, max_len: int) -> str:
    s = s.strip()
    if len(s) <= max_len:
        return s
    return s[: max_len - 1] + "…"


def main():
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    server = os.environ.get("GITHUB_SERVER_URL", "https://github.com").rstrip("/")
    run_id = os.environ.get("GITHUB_RUN_ID", "")
    run_num = os.environ.get("GITHUB_RUN_NUMBER", "")
    week_id = os.environ.get("NOTIFY_WEEK_ID", "")
    pr_url = os.environ.get("NOTIFY_PR_URL", "").strip()
    branch = os.environ.get("NOTIFY_BRANCH", "").strip()
    site_url = os.environ.get("SITE_URL", DEFAULT_SITE).rstrip("/")

    week = load_latest_week()
    data_week_id = week.get("id", week_id or "unknown")
    hero = week.get("hero_title", "")
    articles = week.get("articles", [])

    run_url = f"{server}/{repo}/actions/runs/{run_id}" if repo and run_id else ""

    # GitHub blob / raw URLs for this PR branch (same layout as create-pull-request branch)
    blob_index = ""
    blob_news = ""
    raw_index = ""
    htmlpreview = ""
    if repo and branch:
        # branch may contain slashes (e.g. weekly/2026-W14)
        enc_branch = urllib.parse.quote(branch, safe="")
        blob_index = f"{server}/{repo}/blob/{enc_branch}/index.html"
        blob_news = f"{server}/{repo}/blob/{enc_branch}/data/news.json"
        raw_index = (
            f"https://raw.githubusercontent.com/{repo}/{branch}/index.html"
        )
        htmlpreview = (
            "https://htmlpreview.github.io/?"
            + urllib.parse.quote(raw_index, safe="")
        )

    status_lines = [
        "**運用状況:** 生成 → ビルド → 品質チェックまで完了",
    ]
    if run_url:
        status_lines.append(f"**Actions:** [Run #{run_num}]({run_url})")
    status_lines.append(f"**週ID:** `{data_week_id}`")

    link_lines = []
    if pr_url:
        link_lines.append(f"**PR:** [レビュー・マージはこちら]({pr_url})")
    else:
        link_lines.append(
            "**PR:** （未作成の可能性 — Actions のログを確認してください）"
        )
    link_lines.append(f"**本番サイト（マージ後に更新）:** [{site_url}/]({site_url}/)")
    if blob_index:
        link_lines.append(f"**この更新の index.html（GitHub）:** [ファイルを開く]({blob_index})")
    if htmlpreview:
        link_lines.append(
            f"**簡易ブラウザプレビュー:** [HTMLプレビュー]({htmlpreview})"
            "（CSSが一部崩れる場合があります）"
        )
    if blob_news:
        link_lines.append(f"**今週の JSON:** [news.json]({blob_news})")

    article_lines = []
    for i, a in enumerate(articles, start=1):
        title = a.get("title", "(無題)")
        url = a.get("source_url", "").strip()
        star = " ★" if a.get("featured") else ""
        if url:
            article_lines.append(f"{i}. [{truncate(title, 80)}{star}]({url})")
        else:
            article_lines.append(f"{i}. {truncate(title, 80)}{star}")

    desc_main = "\n".join(status_lines) + "\n\n" + "\n".join(link_lines)
    if hero:
        desc_main += f"\n\n**今週の見出し:**\n{truncate(hero, 300)}"

    # Second chunk: article links (Discord embed description max 4096)
    desc_articles = "**今週の記事リンク（原文）:**\n" + (
        "\n".join(article_lines) if article_lines else "（記事なし）"
    )

    embeds = [
        {
            "title": f"📰 NSCo AI Weekly — {data_week_id}",
            "description": truncate(desc_main, 4090),
            "color": COLOR_OK,
            "footer": {"text": "GitHub Actions — Monday 09:00 JST"},
        }
    ]

    if len(desc_articles) <= 4096:
        embeds.append(
            {
                "title": "記事リンク一覧",
                "description": desc_articles,
                "color": COLOR_WARN,
            }
        )
    else:
        # Split into multiple embeds if needed (max 10 embeds; we use article fields)
        chunks: list[str] = []
        buf: list[str] = []
        for line in article_lines:
            candidate = "\n".join(buf + [line])
            if len(candidate) > 3800:
                chunks.append("\n".join(buf))
                buf = [line]
            else:
                buf.append(line)
        if buf:
            chunks.append("\n".join(buf))
        for i, ch in enumerate(chunks):
            embeds.append(
                {
                    "title": f"記事リンク ({i + 1}/{len(chunks)})",
                    "description": "**今週の記事リンク（原文）:**\n" + ch,
                    "color": COLOR_WARN,
                }
            )

    # Discord allows max 10 embeds
    embeds = embeds[:10]

    print(json.dumps({"embeds": embeds}, ensure_ascii=False))


if __name__ == "__main__":
    main()
