"""Run one scan: python -m jambooker [--state PATH] [--only meteor,groove,ulpi,duvdevan,imagine] [--no-notify] [--alert-first-run]"""

import argparse
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

from . import state
from .config import SETTINGS
from .http import Http
from .notifiers import build_notifiers, format_lines
from .sources import ALL_SOURCES


def not_in_past(slots, tz):
    now = datetime.now(ZoneInfo(tz))
    today, hhmm = now.date(), now.strftime("%H:%M")
    return [s for s in slots if s.day > today or (s.day == today and s.start > hhmm)]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", default="state/open_slots.json")
    ap.add_argument("--only", default="", help="comma-separated venue names")
    ap.add_argument("--no-notify", action="store_true")
    ap.add_argument("--alert-first-run", action="store_true",
                    help="on the very first run, alert on everything open instead of just recording it")
    args = ap.parse_args(argv)

    wanted = SETTINGS.wanted
    http = Http()
    only = {x.strip().lower() for x in args.only.split(",") if x.strip()}

    found, failed = [], []
    for cls in ALL_SOURCES:
        if only and cls.name.lower() not in only:
            continue
        try:
            slots = cls(http, wanted).scan()
            print(f"{cls.name}: {len(slots)} matching free slots")
            found.extend(slots)
        except Exception as e:
            print(f"{cls.name}: FAILED: {e}", file=sys.stderr)
            failed.append(cls.name)

    found = not_in_past(found, wanted.timezone)
    for line in format_lines(found):
        print("  open: " + line)

    previous = state.load(args.state)
    new, keys = state.diff(previous, found, failed)
    if previous is None:
        print("First run: recorded current openings as baseline.")
        if args.alert_first_run:
            new = sorted(found)

    if new and not args.no_notify:
        for n in build_notifiers():
            n.notify(new)
    elif not new:
        print("No new openings.")

    state.save(args.state, keys)
    # Fail the run only if every source failed, so one flaky site doesn't hide the other.
    return 1 if failed and len(failed) == len([c for c in ALL_SOURCES if not only or c.name.lower() in only]) else 0


if __name__ == "__main__":
    sys.exit(main())
