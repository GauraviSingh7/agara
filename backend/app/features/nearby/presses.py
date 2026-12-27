"""The rules of one press: what place it may name, how long it lasts, and how often.

The limits are what stop someone from pressing, moving and pressing again until they find where
the other is. So a press is used up whether or not it matches, and stopping gives nothing back.
"""

from collections.abc import Collection
from datetime import date, datetime, time, timedelta
from functools import lru_cache

import h3

from app.features.places.data import load
from app.features.places.search import areas_of
from app.voice.context import INDIA
from app.voice.errors import Refused

from .models import Press, PressRequest

# Days are counted in this one zone for every pair. Nobody can change it, so two people in two
# time zones, or one who changes theirs, never get an extra day.
ZONE = INDIA
RESOLUTION = 7
BUTTON_LASTS = timedelta(hours=2)
A_DAY, A_WEEK = 1, 2
# Seven days in a row, and not Monday to Sunday, which would allow four presses in four days.
WEEK = timedelta(days=7)


@lru_cache
def known_areas() -> frozenset[str]:
    return frozenset(areas_of(load()))


def day_of(moment: datetime) -> date:
    return moment.astimezone(ZONE).date()


def read(request: PressRequest, now: datetime) -> Press:
    """The press to keep, its time cut to the most allowed. Says what is wrong with the request,
    which depends only on what this person sent."""
    if request.cell is not None:
        area, cell = None, _cell(request.cell)
        latest = now + BUTTON_LASTS
    else:
        area, cell = " ".join(request.area.casefold().split()), None
        if area not in known_areas():
            raise Refused("I don't know that area.")
        latest = datetime.combine(day_of(now) + timedelta(days=1), time(), ZONE)
    until = min(request.until, latest)
    if until <= now:
        raise Refused("That time has passed.")
    return Press(until=until, area=area, cell=cell)


def next_day(used: Collection[date], today: date) -> date:
    """The first day, from today, on which the limits allow a press."""
    day = today
    while (
        sum(one == day for one in used) >= A_DAY
        or sum(day - WEEK < one <= day for one in used) >= A_WEEK
    ):
        day += timedelta(days=1)
    return day


def may_press(used: Collection[date], today: date) -> bool:
    return next_day(used, today) == today


def _cell(sent: str) -> str:
    """Refuses anything that isn't a resolution 7 cell, and writes it the one way H3 does."""
    if not (h3.is_valid_cell(sent) and h3.get_resolution(sent) == RESOLUTION):
        raise Refused("That isn't a map cell I can use.")
    return h3.int_to_str(h3.str_to_int(sent))
