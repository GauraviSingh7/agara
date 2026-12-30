"""What suggestions need from moments. The one place where the two features meet.

Each call may arrive twice, from a double tap or a retry after a failure, and the second must
change nothing.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from app.features.moments.models import Window


@dataclass(frozen=True)
class Offer:
    """One in-person moment to put to the other person, with the place still open."""

    moment_id: UUID
    set_id: UUID
    asker_id: UUID
    person_id: UUID
    other_id: UUID
    # The shortest visit on offer. The chosen place's own length comes with the answer.
    minutes: int
    windows: tuple[Window, ...]
    # The start times, at most three.
    options: tuple[datetime, ...]


@dataclass(frozen=True)
class Picked:
    """The place and time to put on the moment. The place's kind there is "named"."""

    moment_id: UUID
    set_id: UUID
    user_id: UUID
    place_id: str
    place_name: str
    start: datetime
    minutes: int


class Meetings(Protocol):
    async def offer(self, offer: Offer) -> None:
        """Make the moment with that id, and tell the other person."""

    async def settle(self, picked: Picked) -> None:
        """Name the place on the moment and agree the time. Raise Refused if that can't be."""

    async def decline(self, moment_id: UUID, user_id: UUID) -> None:
        """The other person turned it down: close the moment."""
