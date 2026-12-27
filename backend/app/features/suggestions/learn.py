"""What an answer changes, and how long things rest. Only the one who answered is touched.

"Not now", crossing a card out, "none of these" and silence say nothing about taste, so they change
nothing: a bad evening is not a dislike.
"""

from dataclasses import replace
from datetime import date, timedelta
from typing import Literal

from app.features.places.models import Kind

from .engine import nearest
from .tastes import Tastes

Answer = Literal["yes", "none_of_these", "not_this_kind", "not_now"]

# A place shown to a pair stays away this long, and less when they only said "not now".
REST_DAYS = 56
SOON_DAYS = 14
PAUSE_DAYS = 14


def after(tastes: Tastes, answer: Answer, kind: Kind | None, today: date) -> Tastes:
    """Their tastes after this answer. `kind` is the one they took or turned down."""
    if answer == "yes":
        points = tastes.points(kind)
        return _with(tastes, kind, points + nearest(100 - points, 10))
    if answer == "not_this_kind":
        paused = {**tastes.paused, kind: today + timedelta(days=PAUSE_DAYS)}
        fallen = _with(tastes, kind, nearest(tastes.points(kind) * 85, 100))
        return replace(fallen, paused=paused)
    return tastes


def rest_days(answer: Answer | None, crossed_out: bool) -> int:
    """For a place that was shown. No answer yet, or ever, counts like not being picked."""
    return SOON_DAYS if answer == "not_now" and not crossed_out else REST_DAYS


def _with(tastes: Tastes, kind: Kind, points: int) -> Tastes:
    return replace(tastes, learned={**tastes.learned, kind: points})
