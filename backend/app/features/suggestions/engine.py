"""Which places to suggest to two people. No AI, no reading or writing, and whole numbers only.

A place is removed by the first filter it fails, and nothing records which one: "removed by a need"
would tell one person about the other's needs. What is left is scored, and the best of three
different kinds are the cards. The same input always gives the same answer.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from typing import get_args

from app.features.moments.models import Window
from app.features.places.models import INDIA, PRICE_BANDS, Kind, Place, is_open

from .tastes import Tastes

VERSION = "1"
# We have no real travel times, so half an hour is allowed to get there and to get home.
TRIP = timedelta(minutes=30)
# Used to see whether a place fits the free time, when nobody has recorded how long a visit takes.
USUAL_VISIT = 90
FIT_FLOOR = 30
FESTIVAL_BONUS = 5
CARDS = 3
# Where we could not read the hours, a visit may only begin between these. The card says to check.
UNKNOWN_HOURS_STARTS = (time(10), time(20))
_HALF_HOUR = timedelta(minutes=30)


@dataclass(frozen=True)
class Shown:
    """This pair has seen this place, and won't again until the rest is over."""

    on: date
    rest_days: int


@dataclass(frozen=True)
class History:
    places: Mapping[str, Shown] = field(default_factory=dict)
    # The last day each kind was shown to them.
    kinds: Mapping[Kind, date] = field(default_factory=dict)


@dataclass(frozen=True)
class Scored:
    place: Place
    score: int
    # The two fits, without saying whose is whose.
    lower: int
    higher: int
    festival: str | None = None


@dataclass(frozen=True)
class Result:
    cards: list[Scored]
    # One total for all the filters together.
    removed: int


def nearest(number: int, divisor: int) -> int:
    """Divide and round, halves to the even number, as the design's worked cases do."""
    whole, rest = divmod(number, divisor)
    return whole + (2 * rest > divisor or (2 * rest == divisor and whole % 2))


def fit(tastes: Tastes, place: Place) -> int:
    """60 parts the kind, 20 each for two moods. A mood the place lacks counts as neither way."""
    moods = [tastes.points(mood) for mood in place.moods]
    first, second = (*moods, *[tastes.points("")] * 2)[:2]
    kind = tastes.points(place.kind, place.appeal)
    return nearest(6 * kind + 2 * first + 2 * second, 10)


def pair_fit(lower: int, higher: int) -> int:
    """75 parts the one who likes it less, so that nobody is dragged along."""
    return nearest(3 * lower + higher, 4)


def visit(place: Place) -> timedelta:
    return timedelta(minutes=place.visit_minutes or USUAL_VISIT)


def open_at(place: Place, start: datetime) -> bool:
    """Whether a visit may begin then. Unknown hours are taken only in the middle of the day."""
    known = is_open(place.hours, start, int(visit(place).total_seconds() // 60))
    if known is None:
        first, last = UNKNOWN_HOURS_STARTS
        return first <= start.astimezone(INDIA).time() <= last
    return known


def first_start(place: Place, windows: Iterable[Window]) -> datetime | None:
    """The first moment they could begin a visit, with both trips inside their free time."""
    for window in sorted(windows, key=lambda w: w.start):
        lo, hi = window.start + TRIP, window.end - TRIP - visit(place)
        for start in sorted([lo, *_openings(place, lo, hi)]):
            if start <= hi and open_at(place, start):
                return start
    return None


def offer_times(
    places: list[Place], windows: Iterable[Window], most: int = 3
) -> list[tuple[datetime, tuple[str, ...]]]:
    """Up to `most` start times, each with the places it works for. Every place that fits the
    free time at all gets at least one, as long as there are no more places than times."""
    fits: dict[datetime, set[str]] = {}
    for window in windows:
        for place in places:
            lo, hi = window.start + TRIP, window.end - TRIP - visit(place)
            for start in [lo, *_openings(place, lo, hi), *_half_hours(lo, hi)]:
                if start <= hi and open_at(place, start):
                    fits.setdefault(start, set()).add(place.id)
    chosen: list[datetime] = []
    covered: set[str] = set()

    def best(starts):
        # A time that serves more of the places still without one, then a round time, then sooner.
        return min(
            starts,
            key=lambda s: (-len(fits[s] - covered), -len(fits[s]), s.minute % 30 != 0, s),
        )

    while len(chosen) < most:
        # After every place has a time, the rest are kept an hour apart, to be worth choosing.
        useful = [s for s in fits if fits[s] - covered] or [
            s for s in fits if all(abs(s - c) >= 2 * _HALF_HOUR for c in chosen)
        ]
        if not useful:
            break
        chosen.append(best(useful))
        covered |= fits[chosen[-1]]
    return [(s, tuple(p.id for p in places if p.id in fits[s])) for s in sorted(chosen)]


def suggest(
    places: Iterable[Place],
    one: Tastes,
    two: Tastes,
    windows: list[Window],
    *,
    today: date,
    history: History | None = None,
    festivals: Mapping[date, str] | None = None,
) -> Result:
    history, festivals = history or History(), festivals or {}
    places = list(places)
    scored = []
    for place in places:
        # The filters, in the design's order, whose numbers 1 and 5 are gone.
        # 2: every need either of them stated is a clear yes. Unknown counts as no.
        if any(getattr(place, need) != "yes" for need in one.needs | two.needs):
            continue
        # 3: it fits the free time and the opening hours.
        start = first_start(place, windows)
        if start is None:
            continue
        # 4: the lower of the two price ceilings.
        #    A price we don't know passes only if neither set a ceiling below the highest.
        ceiling = min(one.price_ceiling, two.price_ceiling)
        price = PRICE_BANDS[-1] if place.price is None else place.price
        if price > ceiling:
            continue
        # 6: they have not seen it lately.
        shown = history.places.get(place.id)
        if shown and (today - shown.on).days < shown.rest_days:
            continue
        # 7: neither has rested this kind.
        if any(today <= t.paused.get(place.kind, date.min) for t in (one, two)):
            continue
        # 8: neither would dislike it.
        lower, higher = sorted((fit(one, place), fit(two, place)))
        if lower < FIT_FLOOR:
            continue
        festival = festivals.get(start.astimezone(INDIA).date())
        festival = festival if festival in place.festivals else None
        score = min(100, pair_fit(lower, higher) + (FESTIVAL_BONUS if festival else 0))
        scored.append(Scored(place, score, lower, higher, festival))
    return Result(_three_kinds(scored, history), len(places) - len(scored))


def kinds_to_search(one: Tastes, two: Tastes, history: History, today: date) -> tuple[Kind, ...]:
    """The kinds worth looking for: those that score best for both, leaving out any that one of
    them is resting or would dislike. Between equals, the one they have not seen for longest."""
    scores = {}
    for kind in get_args(Kind):
        lower, higher = sorted((one.points(kind), two.points(kind)))
        if lower >= FIT_FLOOR and all(today > t.paused.get(kind, date.min) for t in (one, two)):
            scores[kind] = (-pair_fit(lower, higher), history.kinds.get(kind, date.min))
    return tuple(sorted(scores, key=scores.get)[:CARDS])


def _three_kinds(scored: list[Scored], history: History) -> list[Scored]:
    def order(card: Scored):
        last = history.kinds.get(card.place.kind, date.min)
        return (-card.score, -card.lower, last, card.place.id)

    best: dict[Kind, Scored] = {}
    for card in sorted(scored, key=order):
        best.setdefault(card.place.kind, card)
    return list(best.values())[:CARDS]


def _openings(place: Place, lo: datetime, hi: datetime) -> list[datetime]:
    """When it opens between these two, as that may be later than they can get there."""
    found = []
    day, last = lo.astimezone(INDIA).date(), hi.astimezone(INDIA).date()
    while day <= last:
        midnight = datetime.combine(day, time(), INDIA)
        stretches = place.hours and place.hours[day.weekday()]
        if stretches is None:
            starts = [datetime.combine(day, UNKNOWN_HOURS_STARTS[0], INDIA)]
        else:
            starts = [midnight + timedelta(minutes=stretch.opens) for stretch in stretches]
        for opens in starts:
            if lo <= opens <= hi:
                found.append(opens.astimezone(lo.tzinfo))
        day += timedelta(days=1)
    return found


def _half_hours(lo: datetime, hi: datetime) -> list[datetime]:
    here = lo.astimezone(INDIA)
    start = here.replace(minute=here.minute // 30 * 30, second=0, microsecond=0)
    if start < here:
        start += _HALF_HOUR
    found = []
    while start <= hi:
        found.append(start.astimezone(lo.tzinfo))
        start += _HALF_HOUR
    return found
