"""When may we suggest a place? Only here.

A person must have checked, within the last 60 days, that it is still open, its hours for all
seven days, its price and whether there are steps. A listing on a map or a website is never
enough: in our spot check, map hours matched the venue's own site for two places in seven.

Do not add a way around this.
"""

from dataclasses import replace
from datetime import date, datetime, timedelta

from .models import INDIA, UNKNOWN, Place

GOOD_FOR = timedelta(days=60)
# What a check must fill in before a place can be suggested.
REQUIRED = ("still_open", "hours", "price", "step_free")
# What only says which place we mean. It needs no check of its own.
_NAMING = ("name", "city", "area", "kind", "link")


def today_in_india() -> date:
    return datetime.now(INDIA).date()


def checked(place: Place, fact: str, today: date) -> bool:
    """Did a person check this fact, recently enough?"""
    source = place.sources.get(fact)
    if not place.knows(fact) or source is None or source.checked_on is None:
        return False
    # "import" is a program, not a person.
    return source.checked_by != "import" and timedelta(0) <= today - source.checked_on <= GOOD_FOR


def missing(place: Place, today: date) -> list[str]:
    """The required facts still to be checked. Empty for a place we may suggest."""
    return [
        fact
        for fact in REQUIRED
        if not checked(place, fact, today) or (fact == "hours" and None in place.hours)
    ]


def usable(place: Place, today: date) -> Place | None:
    """The place as we may talk about it, or None when we may not suggest it at all.

    What comes back holds only what a person checked recently. Anything else, however it was
    listed, reads as unknown, so that an old "vegetarian" from a map never meets a need.
    """
    # A place checked and found closed stays out.
    if missing(place, today) or place.still_open != "yes":
        return None
    stale = {
        fact: unknown
        for fact, unknown in UNKNOWN.items()
        if fact not in _NAMING and not checked(place, fact, today)
    }
    sources = {fact: source for fact, source in place.sources.items() if fact not in stale}
    return replace(place, **stale, sources=sources)
