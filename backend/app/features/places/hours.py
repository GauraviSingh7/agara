"""Opening hours as people type and read them: "10:00-18:00", "12-15:30, 19-23:30"."""

import re

from .models import WEEKDAYS, Hours, Stretch

_TIME = r"(\d{1,2})(?::(\d{2}))?"
_STRETCH = re.compile(rf"{_TIME}\s*-\s*{_TIME}")
# Days, then what is true on them.
_PART = re.compile(r"([a-z][a-z,\- ]*?)\s+(closed|unknown|\d.*)")


def read_stretch(text: str) -> Stretch:
    found = _STRETCH.fullmatch(text.strip())
    if not found:
        raise ValueError(f"write times like 10:00-18:00, not {text!r}")
    first_hour, first_minute, last_hour, last_minute = (int(part or 0) for part in found.groups())
    opens, closes = first_hour * 60 + first_minute, last_hour * 60 + last_minute
    if first_hour > 23 or first_minute > 59 or last_minute > 59 or closes > 24 * 60:
        raise ValueError(f"{text!r} is not a time of day")
    if opens == closes:
        raise ValueError(f"{text!r} opens and closes together. All day is 00:00-24:00")
    # "11:00-00:30" closes on the next day.
    return Stretch(opens, closes if closes > opens else closes + 24 * 60)


def write_stretch(stretch: Stretch) -> str:
    closes = stretch.closes if stretch.closes <= 24 * 60 else stretch.closes - 24 * 60
    return f"{_clock(stretch.opens)}-{_clock(closes)}"


def _clock(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def read_week(text: str) -> Hours:
    """ "tue-fri 10-18; sat,sun 11-19; mon closed". A day that isn't mentioned stays unknown."""
    week: list = [None] * 7
    said: set[int] = set()
    for part in filter(None, (p.strip() for p in text.casefold().split(";"))):
        found = _PART.fullmatch(part)
        if not found:
            raise ValueError(f"write days then times, such as 'mon-fri 10-18', not {part!r}")
        days, what = _days(found[1]), found[2].strip()
        if said & days:
            raise ValueError("a day is written twice")
        said |= days
        if what == "unknown":
            continue
        stretches = () if what == "closed" else tuple(map(read_stretch, what.split(",")))
        for day in days:
            week[day] = stretches
    if not said:
        raise ValueError("no days given")
    return tuple(week)


def _days(text: str) -> set[int]:
    days: set[int] = set()
    for item in (i.strip() for i in text.split(",")):
        if item == "daily":
            days |= set(range(7))
            continue
        first, _, last = item.partition("-")
        start, end = _day(first), _day(last or first)
        # "sat-mon" goes round the end of the week.
        days |= {(start + step) % 7 for step in range((end - start) % 7 + 1)}
    return days


def _day(text: str) -> int:
    name = text.strip()[:3]
    if name not in WEEKDAYS:
        raise ValueError(f"{text!r} is not a day. Use mon, tue, wed, thu, fri, sat or sun")
    return WEEKDAYS.index(name)
