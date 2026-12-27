"""One set of suggestions for two people, from being made until it is answered.

made: only the asker has seen it, and nothing has been sent. sent: they crossed one out (or none)
and said yes. answered: the other person chose, or turned it down. A made or sent set that nobody
acts on reads as expired; nothing has to run for that to happen.

It holds what the design says to log, and never why a place was left out.
"""

from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Literal
from uuid import UUID

from app.features.moments.models import Window, now
from app.features.places.models import Kind, Place

from .learn import Answer
from .reasons import Code

State = Literal["made", "sent", "answered", "expired"]
# For a pair in one day: the first set, and two more.
MOST_A_DAY = 3


@dataclass(frozen=True)
class Card:
    place_id: str
    name: str
    kind: Kind
    score: int
    lower: int
    higher: int
    festival: str | None = None
    # Each person's own, and only ever shown to them.
    asker_reasons: tuple[Code, ...] = ()
    other_reasons: tuple[Code, ...] = ()


@dataclass(frozen=True)
class Time:
    start: datetime
    # The places on offer that are open then.
    place_ids: tuple[str, ...]


@dataclass(frozen=True)
class SuggestionSet:
    id: UUID
    asker_id: UUID
    # The other person, in the asker's circle, and their account.
    person_id: UUID
    other_id: UUID
    # In the shuffled order they are shown in.
    cards: tuple[Card, ...]
    windows: tuple[Window, ...]
    expires_at: datetime
    # How many places the filters took out, all together.
    removed: int
    engine: str
    language: str
    # False would mean nobody asked. That is not built.
    asked: bool = True
    state: State = "made"
    crossed: str | None = None
    times: tuple[Time, ...] = ()
    moment_id: UUID | None = None
    answer: Answer | None = None
    answered_at: datetime | None = None
    place_id: str | None = None
    chosen_start: datetime | None = None
    happened: bool | None = None
    created_at: datetime = field(default_factory=now)
    # The cards' places as they were found, so that sending and picking use what was shown.
    places: tuple[Place, ...] = ()

    def closed_at(self, at: datetime) -> "SuggestionSet":
        """No longer on offer from `at`, with no answer from anyone."""
        return replace(self, expires_at=at)

    def state_at(self, at: datetime) -> State:
        if self.state in ("made", "sent") and self.expires_at <= at:
            return "expired"
        return self.state

    @property
    def left(self) -> tuple[Card, ...]:
        """What the other person is offered."""
        return tuple(card for card in self.cards if card.place_id != self.crossed)

    def place(self, place_id: str) -> Place | None:
        return next((place for place in self.places if place.id == place_id), None)

    def card(self, place_id: str) -> Card | None:
        return next((card for card in self.left if card.place_id == place_id), None)
