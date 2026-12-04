from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo


def today_local(tz: str) -> date:
    return datetime.now(ZoneInfo(tz)).date()


def candidate_days(start: date, horizon_days: int, weekdays) -> list:
    return [
        start + timedelta(days=i)
        for i in range(horizon_days + 1)
        if (start + timedelta(days=i)).weekday() in weekdays
    ]


def add_minutes(hhmm: str, minutes: int) -> str:
    h, m = map(int, hhmm.split(":"))
    total = (h * 60 + m + minutes) % (24 * 60)
    return f"{total // 60:02d}:{total % 60:02d}"
