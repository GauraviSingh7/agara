"""A public place as a web search found it, holding only what our code could check.

Unknown is a real answer everywhere: None, "unknown" or empty. Nothing fills it in.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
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
MOST_MOODS = 2
_DAY = 24 * 60


class Stretch(NamedTuple):
    """One opening, in minutes from that day's midnight. `closes` passes 1440 after midnight."""

    opens: int
    closes: int


# For each weekday from Monday: its stretches, () when closed, None when we don't know.
Hours = tuple[tuple[Stretch, ...] | None, ...]


@dataclass(frozen=True)
class Place:
    # A slug of the name and area, so that the same place found again has the same id.
    id: str
    name: str
    city: str
    area: str
    kind: Kind
    # The search result that names it.
    source_url: str = ""
    moods: tuple[Mood, ...] = ()
    price: int | None = None
    hours: Hours | None = None
    # The words `hours` was read from, to show as "listed as". None when we could not read them.
    hours_listed: str | None = None
    visit_minutes: int | None = None
    veg: Answer = "unknown"
    jain: Answer = "unknown"
    halal: Answer = "unknown"
    step_free: Answer = "unknown"
    seating: Answer = "unknown"
    # How widely liked we think it is, for someone who has never said what they like.
    appeal: int | None = None
    festivals: tuple[str, ...] = ()

    def __post_init__(self):
        _require(bool(self.id and self.name and self.city and self.area), self, "has a blank")
        _require(self.kind in get_args(Kind), self, "has a kind we don't know")
        _require(len(set(self.moods)) == len(self.moods) <= MOST_MOODS, self, "has too many moods")
        _require(set(self.moods) <= set(get_args(Mood)), self, "has a mood we don't know")
        _require(self.price is None or self.price in PRICE_BANDS, self, "has a price outside 0-3")
        _require(self.hours is None or len(self.hours) == 7, self, "needs seven days of hours")


def _require(true: bool, place: Place, problem: str) -> None:
    if not true:
        raise ValueError(f"{place.id} {problem}")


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
