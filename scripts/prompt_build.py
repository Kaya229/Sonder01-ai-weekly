"""User + system prompts for the weekly Gemini run."""

from __future__ import annotations

from prompts import NEWS_SEARCH_PROMPT, SYSTEM_PROMPT
from week_calendar import WeekInfo


def build_prompt(week_info: WeekInfo) -> str:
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


def build_system_instruction(week_info: WeekInfo) -> str:
    anchor = (
        f"\n\n【現在日時アンカー（JST）】\n"
        f"- 今日は {week_info['today_jst_iso']} です。\n"
        f"- 採用する記事の公開日は原則 {week_info['rolling_start_iso']}〜{week_info['rolling_end_iso']} "
        f"（{week_info['rolling_range_jp']}）に収めてください。\n"
        f"- いまは {week_info['current_year']} 年です。過去の例示（例: 2025年固定）に置き換えないでください。\n"
    )
    return SYSTEM_PROMPT.strip() + anchor
