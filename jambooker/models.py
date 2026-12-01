from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True, order=True)
class Slot:
    """A free rehearsal slot that matches the band's wanted window."""

    day: date
    start: str  # "HH:MM", local Israel time
    end: str  # "HH:MM" (may be past midnight, e.g. "00:00")
    venue: str  # e.g. "Meteor", "Groove"
    room: str  # e.g. "A", "main"
    url: str = ""

    @property
    def key(self) -> str:
        """Stable id used to remember which slots were already announced."""
        return f"{self.venue}|{self.room}|{self.day.isoformat()}|{self.start}"
