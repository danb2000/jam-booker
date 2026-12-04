"""ULPI rehearsal room (ulpi.co.il/rehearsal-room), HaKishor 1, Tel Aviv.

One room, open 24/7, booked online. The booking calendar on the page is drawn
from a public read-only GET:

    /api/studio/calendar/month?month=YYYY-MM&room=main&duration=2

which returns, per date, "freeRanges" and "busyRanges" in local Israel time
("24:00" = end of day). Checked against the on-page calendar 04.12.2026.
(The sibling /api/studio/weekly endpoint did NOT match the calendar; unused.)
"""

from datetime import timedelta

from ..models import Slot
from ..timeutil import add_minutes, candidate_days, today_local

BASE = "https://www.ulpi.co.il"
PAGE = BASE + "/rehearsal-room"
API = BASE + "/api/studio/calendar/month"
DAY = 24 * 60


def _to_min(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


def free_ranges(day_entry):
    if not day_entry or day_entry.get("status") != "available":
        return []
    return [(_to_min(r["start"]), _to_min(r["end"])) for r in day_entry.get("freeRanges") or []]


def window_free(by_date, day, start, minutes):
    """True if [start, start+minutes) on `day` is free, following past midnight if needed."""
    w0 = _to_min(start)
    w1 = w0 + minutes
    today_part = min(w1, DAY)
    if not any(a <= w0 and today_part <= b for a, b in free_ranges(by_date.get(day.isoformat()))):
        return False
    if w1 > DAY:
        nxt = free_ranges(by_date.get((day + timedelta(days=1)).isoformat()))
        return any(a == 0 and w1 - DAY <= b for a, b in nxt)
    return True


def parse(by_date, wanted, today):
    found = []
    for day in candidate_days(today, wanted.horizon_days, wanted.weekdays):
        for ws in wanted.start_times:
            if window_free(by_date, day, ws, wanted.duration_minutes):
                found.append(
                    Slot(
                        day=day,
                        start=ws,
                        end=add_minutes(ws, wanted.duration_minutes),
                        venue="ULPI",
                        room="main",
                        url=PAGE,
                    )
                )
    return found


class UlpiSource:
    name = "ULPI"

    def __init__(self, http, wanted):
        self.http = http
        self.wanted = wanted

    def scan(self):
        today = today_local(self.wanted.timezone)
        last = today + timedelta(days=self.wanted.horizon_days + 1)  # +1 for past-midnight windows
        months = sorted({f"{d.year}-{d.month:02d}" for d in (today, last)})
        hours = max(2, -(-self.wanted.duration_minutes // 60))
        by_date = {}
        for month in months:
            payload = self.http.get_json(API, {"month": month, "room": "main", "duration": hours})
            days = payload.get("days")
            if not isinstance(days, list):
                raise RuntimeError(f"ULPI: unexpected response for {month} (site changed?)")
            for d in days:
                by_date[d["date"]] = d
        return parse(by_date, self.wanted, today)
