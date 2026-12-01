"""What the band is looking for. Edit here, not in the scanners."""

from dataclasses import dataclass, field


@dataclass
class Wanted:
    # Python weekday numbers: Mon=0 ... Sun=6. Israeli work week = Sun-Thu.
    weekdays: tuple = (6, 0, 1, 2, 3)
    start_times: tuple = ("21:00", "22:00")
    duration_minutes: int = 120
    horizon_days: int = 14  # how far ahead to look
    timezone: str = "Asia/Jerusalem"


@dataclass
class Politeness:
    delay_between_requests_s: float = 1.5
    timeout_s: float = 20.0
    user_agent: str = "jam-booker/0.1 (personal availability checker)"


@dataclass
class Settings:
    wanted: Wanted = field(default_factory=Wanted)
    politeness: Politeness = field(default_factory=Politeness)


SETTINGS = Settings()
