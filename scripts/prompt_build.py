"""User + system prompts for the weekly Gemini run."""

from __future__ import annotations

from prompts import CURATION_PROMPT, SYSTEM_PROMPT
from week_calendar import WeekInfo


def build_curation_prompt(week_info: WeekInfo, feed_articles_text: str) -> str:
    return CURATION_PROMPT.format(
        date_range=week_info["date_range"],
        current_week=week_info["current_week"],
        month=week_info["month"],
        year=week_info["year_str"],
        today_jst_iso=week_info["today_jst_iso"],
        rolling_start_iso=week_info["rolling_start_iso"],
        rolling_end_iso=week_info["rolling_end_iso"],
        rolling_range_jp=week_info["rolling_range_jp"],
        current_year=week_info["current_year"],
        feed_articles=feed_articles_text,
    )


def build_system_instruction(week_info: WeekInfo) -> str:
    anchor = (
        f"\n\n【現在日時アンカー（JST）】\n"
        f"- 今日は {week_info['today_jst_iso']} です。\n"
        f"- 採用する記事の公開日は原則 {week_info['rolling_start_iso']}〜{week_info['rolling_end_iso']} "
        f"（{week_info['rolling_range_jp']}）に収めてください。\n"
        f"- いまは {week_info['current_year']} 年です。\n"
    )
    return SYSTEM_PROMPT.strip() + anchor
