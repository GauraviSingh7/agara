"""The design's made-up world for its worked cases: two people, ten places, one afternoon."""

from datetime import datetime, time, timedelta

from app.features.moments.models import Window
from app.features.places.hours import read_week
from app.features.places.models import INDIA
from app.features.suggestions.tastes import Tastes
from tests.places.made_up import TODAY, made_up


def at(hour, minute=0, days=0) -> datetime:
    return datetime.combine(TODAY + timedelta(days), time(hour, minute), INDIA)


def gap(start=16, end=(20, 30), days=0) -> list[Window]:
    return [Window(at(start, days=days), at(*end, days=days))]


def place(id, kind, moods, price=2, hours="daily 09-22", visit=90, **facts):
    return made_up(
        id,
        kind=kind,
        moods=moods,
        price=price,
        hours=read_week(hours),
        visit_minutes=visit,
        **{"veg": "yes"} | facts,
    )


A = Tastes(favourites=("cafe", "park_walk"), crossed="film", learned={"quiet": 80})
B = Tastes(favourites=("meal", "park_walk"), crossed="market", learned={"lively": 30})

PARK = place("park-1", "park_walk", ("quiet", "outdoors"), 0, "daily 06-19", 60, step_free="no")
PLACES = [
    place("cafe-1", "cafe", ("quiet", "new")),
    place("cafe-2", "cafe", ("lively", "outdoors")),
    place("meal-1", "meal", ("quiet", "lively"), 3, veg="no"),
    place("meal-2", "meal", ("quiet", "new")),
    PARK,
    place("temple-1", "heritage", ("quiet", "outdoors"), 0, festivals=("Pongal",)),
    place("show-1", "museum_or_show", ("quiet", "new"), hours="daily 10-18"),
    place("film-1", "film", ("lively", "new"), visit=150),
    place("market-1", "market", ("lively", "outdoors"), 1),
    made_up(
        "old-1",
        kind="cafe",
        moods=("quiet", "outdoors"),
        price=2,
        visit_minutes=90,
        checked_on=TODAY - timedelta(days=80),
    ),
]
