"""JST week boundaries and labels for prompts and news.json."""

from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import TypedDict

JST = timezone(timedelta(hours=9))


class WeekInfo(TypedDict):
    """Structured week metadata used by prompt_build, article_filter, and generate."""

    today: date
    year: int
    week_num: int
    week_id: str
    monday: date
    date_range: str
    current_week: str
    month: str
    month_jp: str
    year_str: str
    today_jst_iso: str
    rolling_start: date
    rolling_end: date
    rolling_start_iso: str
    rolling_end_iso: str
    rolling_range_jp: str
    current_year: str


def get_week_info(today_jst: date | None = None) -> WeekInfo:
    """JST calendar date (GitHub Actions runs in UTC; avoid off-by-one near midnight)."""
    if today_jst is None:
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

    out: WeekInfo = {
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
    return out
