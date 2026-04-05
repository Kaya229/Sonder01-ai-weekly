"""
NSCo AI Weekly — Quality review script.
Validates the latest week in data/news.json and outputs a structured report.
Exit code 0 = pass, 1 = fail (blocking issues found).
"""

import json
import sys
from pathlib import Path

from news_sources import ALLOWED_SOURCE_HOST_SUFFIXES, is_allowed_source_url

BASE_DIR = Path(__file__).resolve().parent.parent
NEWS_JSON = BASE_DIR / "data" / "news.json"

VALID_CATEGORIES = {
    "モデルリリース",
    "規制・ガバナンス",
    "日本市場",
    "ツール・製品",
    "研究・技術",
    "企業・投資",
}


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


def review(week):
    issues = []
    warnings = []
    week_id = week.get("id", "unknown")
    articles = week.get("articles", [])

    hero_title = week.get("hero_title", "")
    if not hero_title:
        issues.append("hero_title が空です")
    elif len(hero_title) < 10:
        warnings.append(f"hero_title が短すぎます ({len(hero_title)}文字)")

    summary = week.get("summary", "")
    if not summary:
        issues.append("summary が空です")
    elif len(summary) < 200:
        warnings.append(f"summary が短い可能性 ({len(summary)}文字、目安500字)")
    elif len(summary) > 1000:
        warnings.append(f"summary が長い可能性 ({len(summary)}文字、目安500字)")

    if len(articles) < 4:
        issues.append(f"記事数が少なすぎます ({len(articles)}件、最低4件)")
    elif len(articles) > 10:
        warnings.append(f"記事数が多めです ({len(articles)}件、目安5〜10件)")

    featured_count = sum(1 for a in articles if a.get("featured"))
    if featured_count == 0:
        issues.append("featured 記事がありません（1件必要）")
    elif featured_count > 1:
        warnings.append(f"featured 記事が{featured_count}件あります（推奨1件）")

    for i, article in enumerate(articles):
        cat = article.get("category", "")
        if cat not in VALID_CATEGORIES:
            issues.append(f"記事[{i}] 不正カテゴリ: '{cat}'")

        if not article.get("title"):
            issues.append(f"記事[{i}] title が空")
        url = article.get("source_url", "")
        if not url:
            issues.append(f"記事[{i}] source_url が空")
        elif not url.startswith("http"):
            warnings.append(f"記事[{i}] source_url が http で始まらない: {url}")
        elif not is_allowed_source_url(url):
            issues.append(
                f"記事[{i}] source_url が許可ドメイン外です: {url} "
                f"（許可: {', '.join(sorted(set(ALLOWED_SOURCE_HOST_SUFFIXES)))}）",
            )

    featured_article = next((a for a in articles if a.get("featured")), None)

    return {
        "week_id": week_id,
        "hero_title": hero_title,
        "article_count": len(articles),
        "featured_title": featured_article["title"] if featured_article else None,
        "categories": list({a.get("category", "") for a in articles}),
        "issues": issues,
        "warnings": warnings,
    }


def format_report(result):
    lines = []
    lines.append(f"## Review: {result['week_id']}")
    lines.append(f"- 記事数: {result['article_count']}件")
    lines.append(f"- hero_title: {result['hero_title']}")
    if result["featured_title"]:
        lines.append(f"- featured: {result['featured_title']}")
    lines.append(f"- カテゴリ: {', '.join(sorted(result['categories']))}")
    lines.append("")

    if result["issues"]:
        lines.append(f"### ISSUES ({len(result['issues'])})")
        for issue in result["issues"]:
            lines.append(f"  - {issue}")
        lines.append("")

    if result["warnings"]:
        lines.append(f"### WARNINGS ({len(result['warnings'])})")
        for warning in result["warnings"]:
            lines.append(f"  - {warning}")
        lines.append("")

    if not result["issues"] and not result["warnings"]:
        lines.append("ALL CHECKS PASSED")

    return "\n".join(lines)


def format_discord_embed(result):
    """Output JSON for Discord webhook embed."""
    has_issues = bool(result["issues"])
    color = 0xFF4444 if has_issues else 0x44BB44

    description_parts = []
    description_parts.append(f"**記事数:** {result['article_count']}件")
    description_parts.append(f"**hero:** {result['hero_title']}")
    if result["featured_title"]:
        description_parts.append(f"**featured:** {result['featured_title']}")

    if result["issues"]:
        description_parts.append(f"\n⚠️ **問題 ({len(result['issues'])}件)**")
        for issue in result["issues"]:
            description_parts.append(f"• {issue}")

    if result["warnings"]:
        description_parts.append(f"\n💡 **注意 ({len(result['warnings'])}件)**")
        for warning in result["warnings"]:
            description_parts.append(f"• {warning}")

    if not has_issues:
        description_parts.append("\n✅ 品質チェック合格 — PR をレビューしてください")

    embed = {
        "embeds": [
            {
                "title": f"📰 NSCo AI Weekly — {result['week_id']}",
                "description": "\n".join(description_parts),
                "color": color,
                "footer": {"text": "GitHub Actions — Weekly Update"},
            }
        ]
    }
    return json.dumps(embed, ensure_ascii=False)


def main():
    output_format = "text"
    if "--discord" in sys.argv:
        output_format = "discord"

    week = load_latest_week()
    result = review(week)

    if output_format == "discord":
        print(format_discord_embed(result))
    else:
        print(format_report(result))

    if result["issues"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
