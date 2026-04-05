from __future__ import annotations

from datetime import date

from week_calendar import get_week_info


def test_get_week_info_known_monday() -> None:
    # 2026-04-06 is a Monday (ISO week 15).
    info = get_week_info(date(2026, 4, 6))
    assert info["week_id"] == "2026-W15"
    assert info["rolling_start_iso"] == "2026-03-31"
    assert info["rolling_end_iso"] == "2026-04-06"
    assert info["monday"] == date(2026, 4, 6)
