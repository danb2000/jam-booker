"""Rooms that take bookings through Plannie (plannieapp.com/?name=<business>).

The public booking flow (service -> date) reads two endpoints, no login:

    GET  new-server.plannieapp.com/users/cw/<business>   business + services
    POST new-server.plannieapp.com/events/anyStation     bookable start times

The POST returns, per day, "events": each one is a start time the business
still offers for the chosen service (epoch ms). A business with several rooms
("stations") exposes one service per room, so the service picks the room.
Checked in the browser 04.12.2026. Read-only: we never continue to step 3.
"""

import re
import urllib.parse
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from ..models import Slot
from ..timeutil import add_minutes, candidate_days, today_local

SITE = "https://plannieapp.com/?name="
API = "https://new-server.plannieapp.com"
HOURS_SUFFIX = re.compile(r"\s*\d+\s*hours?\s*$", re.I)


def pick_services(user, minutes):
    return [s for s in user.get("services") or [] if s.get("durationInMinutes") == minutes and s.get("serviceId")]


def room_label(service, multi_room):
    if not multi_room:
        return "main"
    name = HOURS_SUFFIX.sub("", service.get("name") or "").strip()
    name = re.sub(r"\s*room$", "", name, flags=re.I)
    return name or "main"


def parse(days, venue, room, url, wanted, today):
    tz = ZoneInfo(wanted.timezone)
    ok_days = set(candidate_days(today, wanted.horizon_days, wanted.weekdays))
    found = set()
    for d in days or []:
        for ev in d.get("events") or []:
            if ev.get("status") not in (0, None):
                continue
            t0 = datetime.fromtimestamp(ev["startTime"] / 1000, tz)
            length = (ev["endTime"] - ev["startTime"]) / 60000
            start = t0.strftime("%H:%M")
            if t0.date() in ok_days and start in wanted.start_times and length == wanted.duration_minutes:
                found.add(
                    Slot(
                        day=t0.date(),
                        start=start,
                        end=add_minutes(start, wanted.duration_minutes),
                        venue=venue,
                        room=room,
                        url=url,
                    )
                )
    return sorted(found)


class PlannieSource:
    name = ""  # venue name, set by subclasses
    business = ""  # the ?name= value of the public Plannie page

    def __init__(self, http, wanted):
        self.http = http
        self.wanted = wanted

    def scan(self):
        w = self.wanted
        tz = ZoneInfo(w.timezone)
        today = today_local(w.timezone)
        url = SITE + urllib.parse.quote(self.business)
        user = self.http.get_json(f"{API}/users/cw/{urllib.parse.quote(self.business)}")
        services = pick_services(user, w.duration_minutes)
        if not user.get("_id") or not services:
            raise RuntimeError(f"{self.name}: no {w.duration_minutes}-minute service found (page changed?)")
        multi = len(user.get("stations") or []) > 1
        start = datetime.combine(today, time.min, tz)
        end = datetime.combine(today + timedelta(days=w.horizon_days + 1), time.min, tz)
        found = []
        for svc in services:
            days = self.http.post_json(
                f"{API}/events/anyStation",
                {
                    "userId": user["_id"],
                    "isSingleStation": not multi,
                    "chosenService": {
                        "name": svc.get("name"),
                        "durationInMinutes": svc["durationInMinutes"],
                        "serviceId": svc["serviceId"],
                    },
                    "date": int(start.timestamp() * 1000),
                    "timeZone": w.timezone,
                    "isBundle": False,
                    "cwDateRange": True,
                    "startDate": int(start.timestamp() * 1000),
                    "endDate": int(end.timestamp() * 1000) - 1,
                },
            )
            if not isinstance(days, list):
                raise RuntimeError(f"{self.name}: unexpected response (site changed?)")
            found.extend(parse(days, self.name, room_label(svc, multi), url, w, today))
        return found


class DuvdevanSource(PlannieSource):
    """הדובדבן, Kiryat Ono. One room. No keyboard on site (stand only)."""

    name = "Duvdevan"
    business = "הדובדבןחדרחזרות"


class ImagineSource(PlannieSource):
    """Imagine, Ra'anana. Black room and Red room. Drum kit not confirmed yet."""

    name = "Imagine"
    business = "imagineחדרחזרותלמוזיקאים"
