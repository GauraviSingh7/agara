"""Made-up places for tests. None of them exists."""

from datetime import date

from app.features.places.hours import read_week
from app.features.places.models import FACTS, Place, Provenance

TODAY = date(2026, 12, 28)  # A Monday.


def made_up(id="chai-ghar", checked_on=TODAY, checked_by="Tester", unchecked=(), **facts):
    """A place that passed a full check, except for the facts named in `unchecked`."""
    values = {
        "name": id.replace("-", " ").title(),
        "city": "Bengaluru",
        "area": "Indiranagar and Domlur",
        "kind": "cafe",
        "still_open": "yes",
        "hours": read_week("daily 10-20"),
        "price": 1,
        "step_free": "yes",
    } | facts
    listed = Provenance("https://example.org/listing", "test")
    checked = Provenance(None, "team check: visit", checked_on, checked_by if checked_on else None)
    sources = {fact: listed if fact in unchecked else checked for fact in FACTS if fact in values}
    return Place(id=id, sources=sources, **values)
