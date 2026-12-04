"""Groove (groove-center.org), Kfar Malal. Six rooms, A-F.

Custom WordPress plugin "sound-room-booking". Each room page embeds
window.srbData (ajax_url + nonce). POST admin-ajax.php with
action=srb_check_availability, room_id, date, nonce returns 30-minute slots
with "available" flags. Read-only and works logged out; booking needs an
account (we never book).
"""

import re
from datetime import date

from ..models import Slot
from ..timeutil import add_minutes, candidate_days, today_local

BASE = "https://groove-center.org"
API = BASE + "/wp-admin/admin-ajax.php"
# Room ids seen on the site 01.12.2026. Refreshed from the page on every run.
ROOMS = {"1488": "A", "1489": "B", "1490": "C", "1491": "D", "1492": "E", "1493": "F"}
ROOM_PAGE = BASE + "/%D7%97%D7%93%D7%A8-a-2/"  # /חדר-a-2/
SLOT_MINUTES = 30

NONCE_RE = re.compile(r'"nonce"\s*:\s*"([0-9a-zA-Z]+)"')
ROOM_RE = re.compile(r'id="srb-room-(\d+)"')


def extract_nonce(html):
    m = NONCE_RE.search(html)
    return m.group(1) if m else None


def window_free(slots, start, minutes):
    """slots: list of plugin slot dicts for one room/day."""
    need = minutes // SLOT_MINUTES
    by_time = {}
    for s in slots:
        # Same clock time can appear twice (evening and after-midnight); key on both.
        by_time[(s.get("time"), bool(s.get("is_next_day")))] = s
    t = start
    next_day = False
    for _ in range(need):
        s = by_time.get((t, next_day))
        if not s or not s.get("available"):
            return False
        t = add_minutes(t, SLOT_MINUTES)
        if t == "00:00":
            next_day = True
    return True


def parse_day(payload, room_name, day, wanted):
    slots = ((payload or {}).get("data") or {}).get("slots") or []
    found = []
    for ws in wanted.start_times:
        if window_free(slots, ws, wanted.duration_minutes):
            found.append(
                Slot(
                    day=day,
                    start=ws,
                    end=add_minutes(ws, wanted.duration_minutes),
                    venue="Groove",
                    room=room_name,
                    url=BASE + "/",
                )
            )
    return found


class GrooveSource:
    name = "Groove"

    def __init__(self, http, wanted):
        self.http = http
        self.wanted = wanted

    def scan(self):
        html = self.http.get_text(ROOM_PAGE)
        nonce = extract_nonce(html)
        if not nonce:
            raise RuntimeError("Groove: nonce not found on room page (site changed?)")
        rooms = dict(ROOMS)
        for rid in ROOM_RE.findall(html):
            rooms.setdefault(rid, f"#{rid}")

        found = []
        today = today_local(self.wanted.timezone)
        for day in candidate_days(today, self.wanted.horizon_days, self.wanted.weekdays):
            for rid, name in rooms.items():
                payload = self.http.post_form_json(
                    API,
                    {
                        "action": "srb_check_availability",
                        "room_id": rid,
                        "date": day.isoformat(),
                        "nonce": nonce,
                    },
                )
                if not payload.get("success"):
                    raise RuntimeError(f"Groove: bad response for room {name} {day}")
                found.extend(parse_day(payload, name, day, self.wanted))
        return found
