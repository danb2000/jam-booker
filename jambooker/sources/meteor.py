"""Meteor Productions (מטאור הפקות), Or Yehuda.

The booking page (WordPress + Amelia plugin) exposes free slots through a
public, read-only GET. Rehearsals are fixed 3-hour blocks (18:00, 21:00).

Quirk seen 01.12.2026: the server's "minimum" date is a year behind the real
date and it lists past days as free, so we always filter by our own clock.
"""

from datetime import date

from ..models import Slot
from ..timeutil import add_minutes, candidate_days, today_local

BASE = "https://www.mthafakot.com"
BOOKING_URL = BASE + "/booking"
API = BASE + "/wp-admin/admin-ajax.php"
BLOCK_MINUTES = 180
PARAMS = {
    "action": "wpamelia_api",
    "call": "/slots",
    "serviceId": 1,
    "serviceDuration": BLOCK_MINUTES * 60,
    "providerIds": 1,
    "locationId": 1,
}


def _to_min(hhmm):
    h, m = map(int, hhmm.split(":"))
    return h * 60 + m


def block_fits(block_start, wanted):
    """True if a 3h block starting at block_start contains a wanted window."""
    b0 = _to_min(block_start)
    b1 = b0 + BLOCK_MINUTES
    for ws in wanted.start_times:
        w0 = _to_min(ws)
        if b0 <= w0 and w0 + wanted.duration_minutes <= b1:
            return True
    return False


def parse(payload, wanted, today):
    slots_by_day = (payload.get("data") or {}).get("slots") or {}
    days = {d.isoformat() for d in candidate_days(today, wanted.horizon_days, wanted.weekdays)}
    found = []
    for day_str, times in slots_by_day.items():
        if day_str not in days:
            continue
        for t in times:
            if block_fits(t, wanted):
                found.append(
                    Slot(
                        day=date.fromisoformat(day_str),
                        start=t,
                        end=add_minutes(t, BLOCK_MINUTES),
                        venue="Meteor",
                        room="main",
                        url=BOOKING_URL,
                    )
                )
    return found


class MeteorSource:
    name = "Meteor"

    def __init__(self, http, wanted):
        self.http = http
        self.wanted = wanted

    def scan(self):
        payload = self.http.get_json(API, PARAMS)
        return parse(payload, self.wanted, today_local(self.wanted.timezone))
