"""Made-up places for tests. None of them exists."""

from datetime import date

from app.features.places.models import Place, Stretch

TODAY = date(2026, 12, 28)  # A Monday.


def every_day(text: str):
    """ "daily 10-20" or "daily 17:45-22", as a week of hours."""
    opens, closes = (_minutes(part) for part in text.removeprefix("daily ").split("-"))
    return ((Stretch(opens, closes if closes > opens else closes + 24 * 60),),) * 7


def _minutes(text: str) -> int:
    hours, _, minutes = text.partition(":")
    return int(hours) * 60 + int(minutes or 0)


def made_up(id="chai-ghar", **facts):
    """A place about which everything that matters is known."""
    values = {
        "name": id.replace("-", " ").title(),
        "city": "Bengaluru",
        "area": "Indiranagar and Domlur",
        "kind": "cafe",
        "source_url": f"https://www.example.org/{id}",
        "hours": every_day("daily 10-20"),
        "price": 1,
        "step_free": "yes",
    } | facts
    return Place(id=id, **values)
