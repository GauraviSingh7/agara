"""Why a card is shown, as codes that the screen puts into words.

`reasons` is given the one looking and the place, and nothing else about anyone. So it cannot tell
them anything about the other person: not a taste, a need or a budget.
"""

from typing import Literal

from app.features.places.models import Place

from .tastes import Tastes

Code = Literal["YOU_LIKE_KIND", "OCCASION", "QUIET", "OUTDOORS", "TIME_FITS"]
# The fourth line, which is not a card, and the one answer to any "why not that one?".
CALL_INSTEAD = "CALL_INSTEAD"
NOT_BEST = "NOT_BEST"

LIKES = 70
MOST = 2


def reasons(viewer: Tastes, place: Place, festival: str | None = None) -> tuple[Code, ...]:
    """At most two. `festival` is that day's, if the place suits it: public, like the place."""
    found: list[Code] = []
    if viewer.points(place.kind) >= LIKES:
        found.append("YOU_LIKE_KIND")
    if festival:
        found.append("OCCASION")
    if "quiet" in place.moods:
        found.append("QUIET")
    if "outdoors" in place.moods:
        found.append("OUTDOORS")
    # True of every card.
    found.append("TIME_FITS")
    return tuple(found[:MOST])
