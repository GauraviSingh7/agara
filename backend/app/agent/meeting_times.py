"""The hours and length of a meeting in person. Plain code, like `times.py`.

The numbers are our guess at what suits most families. Tune them once people use it.
"""

import re
from dataclasses import replace
from datetime import datetime, time, timedelta, tzinfo
from typing import Literal

from app.features.moments.models import Window

from .punjabi import in_hindi
from .times import DAY_ENDS, PARTS, When, windows_for

Meal = Literal["breakfast", "lunch", "coffee", "dinner"]

MEETING_MINUTES = 90
# Shorter than this is not worth the way there.
SHORTEST_MEETING = 45
# Time to see the question and to get there, unless they named the hour themselves.
NOTICE_TO_MEET = timedelta(hours=2)
MEAL_HOURS: dict[Meal, tuple[time, time]] = {
    "breakfast": (time(8), time(10)),
    "lunch": (time(12, 30), time(15)),
    "coffee": (time(10), time(19)),
    "dinner": (time(19), time(22)),
}
_MEAL_WORDS: dict[Meal, str] = {
    "breakfast": r"breakfast|nashta|nashte|नाश्ता|नाश्ते",
    "lunch": r"lunch|लंच",
    "coffee": r"coffee|tea|chai|चाय|कॉफ़ी|कॉफी",
    "dinner": r"dinner|डिनर",
}


def meal_in(said: str) -> Meal | None:
    """The one meal they named. "After lunch" only says when."""
    said = in_hindi(said)
    named = [
        meal
        for meal, words in _MEAL_WORDS.items()
        if re.search(
            rf"(?<!after )(?<!before )(?<!\w)(?:{words})(?![\w\u0900-\u097f])", said, re.IGNORECASE
        )
    ]
    return named[0] if len(named) == 1 else None


def minutes_to_meet(minutes: int | None, when: When) -> int:
    """As long as they said. Ours is made shorter to end by ten, before saying that nothing fits."""
    if minutes:
        return minutes
    named = when.at or when.after
    if not named:
        return MEETING_MINUTES
    left = (DAY_ENDS.hour - named.hour) * 60 - named.minute
    return max(SHORTEST_MEETING, min(MEETING_MINUTES, left))


def windows_to_meet(when: When, meal: Meal | None, minutes: int, now: datetime) -> list[Window]:
    """Like `windows_for`, at the hours of the meal and with notice to get there."""
    windows = windows_for(_at_meal_hours(when, meal, minutes), minutes, now)
    if when.at or when.after or when.before:
        return windows
    soonest, length = now + NOTICE_TO_MEET, timedelta(minutes=minutes)
    later = (Window(max(window.start, soonest), window.end) for window in windows)
    return [window for window in later if window.end - window.start >= length]


def at_usual_hours(wanted: When, windows: list[Window], zone: tzinfo) -> When:
    """For moving a meeting to another day. A lunch stays at lunch time, and is not offered at
    seven in the evening. `windows` are the hours it was asked for."""
    if wanted.names_hours or not windows:
        return wanted
    first = min(window.start.astimezone(zone).time() for window in windows)
    last = max(window.end.astimezone(zone).time() for window in windows)
    return replace(wanted, after=first, before=last) if first < last else wanted


def _at_meal_hours(when: When, meal: Meal | None, minutes: int) -> When:
    """An hour they named matters more than the meal. "Sunday afternoon" narrows lunch."""
    if not meal or when.at or when.after or when.before:
        return when
    first, last = MEAL_HOURS[meal]
    if when.part != "any":
        begins, ends = PARTS[when.part]
        narrow = max(first, begins), min(last, ends)
        # "Dinner in the morning" makes no sense, and their own word stands.
        if _minutes_between(*narrow) < minutes:
            return when
        first, last = narrow
    return replace(when, after=first, before=last, part="any")


def _minutes_between(first: time, last: time) -> int:
    return (last.hour - first.hour) * 60 + last.minute - first.minute
