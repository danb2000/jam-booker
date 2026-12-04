from typing import Protocol

HEB_DAYS = ["שני", "שלישי", "רביעי", "חמישי", "שישי", "שבת", "ראשון"]
VENUE_HE = {"Meteor": "מטאור", "Groove": "גרוב", "ULPI": "ULPI", "Duvdevan": "הדובדבן", "Imagine": "Imagine"}


class Notifier(Protocol):
    name: str

    def notify(self, slots) -> None: ...


def format_slot(s):
    venue = VENUE_HE.get(s.venue, s.venue)
    room = "" if s.room == "main" else f" חדר {s.room}"
    return f"{venue}{room}: יום {HEB_DAYS[s.day.weekday()]} {s.day:%d.%m} {s.start}-{s.end}"


def format_lines(slots):
    return [format_slot(s) for s in sorted(slots)]


class ConsoleNotifier:
    name = "console"

    def notify(self, slots):
        print(f"🎸 נפתחו {len(slots)} חלונות חדשים:")
        for line in format_lines(slots):
            print("  " + line)
