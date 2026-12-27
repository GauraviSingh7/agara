"""One person's tastes, their own. Nobody else ever sees them, or learns that they exist.

A taste is a number from 0 to 100 for each kind and mood. Most are never stored: they follow from
what the person picked. Only what their answers have since changed is kept as a number.
"""

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from datetime import date
from typing import get_args

from app.features.places.models import PRICE_BANDS, Kind, Need

FAVOURITE, OTHER, CROSSED, NEVER_ASKED = 85, 45, 15, 50
MOST_FAVOURITES = 2


def plain_area(area: str) -> str:
    """So that "MG Road " and "mg road" are one area."""
    return " ".join(area.casefold().split())


@dataclass(frozen=True)
class Tastes:
    favourites: tuple[Kind, ...] = ()
    crossed: Kind | None = None
    # Only ever what they said. It can tell about health and faith, so it is stored encrypted.
    needs: frozenset[Need] = frozenset()
    # The most they want to pay, as a price band.
    price_ceiling: int = PRICE_BANDS[-1]
    # Where they are happy to go. None chosen means anywhere.
    areas: frozenset[str] = frozenset()
    # Kinds resting after "not this kind", each with the last day of the rest.
    paused: Mapping[Kind, date] = field(default_factory=dict)
    # Points their answers have moved, by kind or mood.
    learned: Mapping[str, int] = field(default_factory=dict)
    # Whether they have told us anything themself.
    said: bool = False

    def __post_init__(self):
        object.__setattr__(self, "areas", frozenset(filter(None, map(plain_area, self.areas))))
        kinds = set(get_args(Kind))
        if not set(self.favourites) <= kinds or self.crossed not in (None, *kinds):
            raise ValueError("a kind we don't know")
        if len(set(self.favourites)) != len(self.favourites) or len(self.favourites) > (
            MOST_FAVOURITES
        ):
            raise ValueError("pick at most two different favourites")
        if self.crossed in self.favourites:
            raise ValueError("a favourite can't be crossed out too")
        if not self.needs <= set(get_args(Need)):
            raise ValueError("a need we don't know")
        if self.price_ceiling not in PRICE_BANDS:
            raise ValueError("a price outside 0-3")

    def points(self, tag: str, appeal: int | None = None) -> int:
        """How much they like a kind or a mood. `appeal` stands in only if never asked."""
        if tag in self.learned:
            return self.learned[tag]
        if tag in self.favourites:
            return FAVOURITE
        if tag == self.crossed:
            return CROSSED
        if tag in get_args(Kind) and (self.favourites or self.crossed):
            return OTHER
        return appeal or NEVER_ASKED

    def chose(self, favourites: tuple[Kind, ...], crossed: Kind | None) -> "Tastes":
        """They answered the first question again. What they say now beats what we had learned."""
        learned = {tag: n for tag, n in self.learned.items() if tag not in get_args(Kind)}
        return replace(self, favourites=favourites, crossed=crossed, learned=learned, paused={})
