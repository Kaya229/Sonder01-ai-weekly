from __future__ import annotations

from datetime import date

import pytest

from article_filter import (
    filter_and_validate_articles,
    obvious_path_year_in_url,
    parse_published_date,
)
from week_calendar import get_week_info


def test_parse_published_date_formats() -> None:
    assert parse_published_date("2026.04.05") == date(2026, 4, 5)
    assert parse_published_date("2026-04-05") == date(2026, 4, 5)
    assert parse_published_date("2026/04/05") == date(2026, 4, 5)
    assert parse_published_date("") is None


def test_obvious_path_year_techcrunch() -> None:
    assert obvious_path_year_in_url("https://techcrunch.com/2025/03/01/foo") == 2025
    assert obvious_path_year_in_url("https://zenn.dev/foo/articles/bar") is None


def test_filter_rolling_window_inclusive() -> None:
    wi = get_week_info(date(2026, 4, 6))
    articles = [
        {
            "title": "a",
            "source_url": "https://zenn.dev/u/articles/a",
            "published_date": "2026.03.31",
            "featured": True,
            "category": "日本市場",
        },
        {
            "title": "b",
            "source_url": "https://zenn.dev/u/articles/b",
            "published_date": "2026.04.06",
            "featured": False,
            "category": "日本市場",
        },
    ]
    kept = filter_and_validate_articles(articles, wi)
    assert len(kept) == 2
    assert kept[0]["source_url"].startswith("https://zenn.dev/")


def test_filter_rejects_before_rolling_start() -> None:
    wi = get_week_info(date(2026, 4, 6))
    articles = [
        {
            "title": "old",
            "source_url": "https://zenn.dev/u/articles/old",
            "published_date": "2026.03.30",
            "featured": True,
            "category": "日本市場",
        },
    ]
    with pytest.raises(SystemExit):
        filter_and_validate_articles(articles, wi)
