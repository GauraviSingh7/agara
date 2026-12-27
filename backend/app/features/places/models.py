"""A public place, and where each thing we say about it came from.

A place reads like any record (`place.price`, `place.hours`). Where a value came from and who
checked it sits beside it (`place.sources["price"]`), so ordinary code never has to unwrap a
fact to use it. A value without a source cannot be made at all.

Unknown is a real answer everywhere: None, "unknown" or empty. Nothing fills it in.
"""

from collections.abc import Mapping
from dataclasses import MISSING, dataclass, field, fields
from datetime import date, datetime, timedelta
from types import MappingProxyType
from typing import Literal, NamedTuple, get_args
from zoneinfo import ZoneInfo

INDIA = ZoneInfo("Asia/Kolkata")

Kind = Literal[
    "cafe",
    "meal",
    "street_food",
    "park_walk",
    "heritage",
    "museum_or_show",
    "film",
    "market",
]
Mood = Literal["quiet", "lively", "outdoors", "new"]
Answer = Literal["yes", "no", "unknown"]
# The needs a person can state. Each is the name of an Answer on a place.
Need = Literal["veg", "jain", "halal", "step_free", "seating"]

# For one person: 0 free, 1 up to Rs 300, 2 up to Rs 800, 3 more than that.
PRICE_BANDS = (0, 1, 2, 3)
APPEAL_MARKS = (40, 50, 60)
MOST_MOODS = 2
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_DAY = 24 * 60


class Stretch(NamedTuple):
    """One opening, in minutes from that day's midnight. `closes` passes 1440 after midnight."""

    opens: int
    closes: int


# For each weekday from Monday: its stretches, () when closed, None when we don't know.
Hours = tuple[tuple[Stretch, ...] | None, ...]


@dataclass(frozen=True)
class Provenance:
    """With the value itself, the five things kept about every fact."""

    # None for a fact that a person found out by going or phoning.
    source_url: str | None
    source_licence: str
    checked_on: date | None = None
    checked_by: str | None = None

    def __post_init__(self):
        if not self.source_licence:
            raise ValueError("a fact needs the licence it is kept under")
        if (self.checked_on is None) != (not self.checked_by):
            raise ValueError("a check has both a date and a name, or neither")


@dataclass(frozen=True)
class Place:
    # A slug. It names the place in the file and in the vectors, and is not a fact about it.
    id: str
    name: str
    city: str
    area: str
    kind: Kind
    moods: tuple[Mood, ...] = ()
    price: int | None = None
    hours: Hours | None = None
    visit_minutes: int | None = None
    veg: Answer = "unknown"
    jain: Answer = "unknown"
    halal: Answer = "unknown"
    step_free: Answer = "unknown"
    seating: Answer = "unknown"
    still_open: Answer = "unknown"
    # How widely liked we think it is, for someone who has never said what they like.
    appeal: int | None = None
    festivals: tuple[str, ...] = ()
    # The place's own page.
    link: str | None = None
    sources: Mapping[str, Provenance] = field(default_factory=dict, hash=False)

    def __post_init__(self):
        object.__setattr__(self, "sources", MappingProxyType(dict(self.sources)))
        _require(bool(self.id and self.name and self.city and self.area), self, "has a blank")
        _require(self.kind in get_args(Kind), self, "has a kind we don't know")
        _require(len(set(self.moods)) == len(self.moods) <= MOST_MOODS, self, "has too many moods")
        _require(set(self.moods) <= set(get_args(Mood)), self, "has a mood we don't know")
        _require(self.price is None or self.price in PRICE_BANDS, self, "has a price outside 0-3")
        _require(self.appeal is None or self.appeal in APPEAL_MARKS, self, "has a strange mark")
        _require(self.visit_minutes is None or self.visit_minutes > 0, self, "has a strange visit")
        for name in (*get_args(Need), "still_open"):
            _require(getattr(self, name) in get_args(Answer), self, f"has a strange {name}")
        _require(self.hours is None or len(self.hours) == 7, self, "needs seven days of hours")
        for name in FACTS:
            _require(
                not self.knows(name) or name in self.sources, self, f"has no source for {name}"
            )

    def knows(self, fact: str) -> bool:
        return getattr(self, fact) != UNKNOWN.get(fact)


def _require(true: bool, place: Place, problem: str) -> None:
    if not true:
        raise ValueError(f"{place.id} {problem}")


# Every fact, in the order the data file lists them, and what each one is when we don't know it.
FACTS = tuple(f.name for f in fields(Place) if f.name not in ("id", "sources"))
# Name, city, area and kind are always known, so they are not here.
UNKNOWN = {f.name: f.default for f in fields(Place) if f.name in FACTS and f.default is not MISSING}


def is_open(hours: Hours | None, start: datetime, minutes: int = 0) -> bool | None:
    """Is it open from `start` for that long? None when the hours don't tell us.

    A time without a zone is read as India's. A stretch that ran past last midnight counts.
    """
    if hours is None:
        return None
    if start.tzinfo:
        start = start.astimezone(INDIA)
    begin = start.hour * 60 + start.minute
    end = begin + minutes
    today = start.date()
    spans = []
    unknown = False
    for offset in range(-1, (end // _DAY) + 1):
        day = hours[(today + timedelta(days=offset)).weekday()]
        if day is None:
            # Not knowing last night matters only in the small hours.
            unknown = unknown or offset >= 0 or begin < 6 * 60
            continue
        spans += [(s.opens + offset * _DAY, s.closes + offset * _DAY) for s in day]
    # Walk forward through stretches that touch, such as two whole days in a row.
    reached = begin
    for opens, closes in sorted(spans):
        if opens <= reached < closes:
            reached = closes
    if reached > begin and reached >= end:
        return True
    return None if unknown else False
