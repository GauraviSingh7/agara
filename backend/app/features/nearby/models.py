"""What goes in and out of nearby, and what is kept."""

from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator


@dataclass(frozen=True)
class Pair:
    """Two accounts, always in the same order, so that a pair has one name from either side."""

    first: UUID
    second: UUID

    @classmethod
    def of(cls, one: UUID, other: UUID) -> "Pair":
        return cls(*sorted((one, other)))


@dataclass(frozen=True)
class Press:
    """One person saying they are up for a plan with one other, until a time.

    It has a typed area or a map cell. It has neither once it has been part of a match: the place
    is forgotten at once, and the rest stays until its time, so that its owner sees the same
    thing whether or not it matched.
    """

    until: datetime
    area: str | None = None
    cell: str | None = None


class PressRequest(BaseModel):
    """There is no field for a latitude or a longitude, and a field we don't know is refused."""

    model_config = ConfigDict(extra="forbid")

    area: str | None = Field(default=None, max_length=60)
    # An H3 cell of resolution 7, worked out on the phone.
    cell: str | None = Field(default=None, max_length=16)
    until: AwareDatetime

    @model_validator(mode="after")
    def _one_place(self):
        if (self.area is None) == (self.cell is None):
            raise ValueError("send an area or a cell, and not both")
        return self


class SwitchOnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # The person says so themself. There is no switching on without it.
    adult: Literal[True]


class Answer(BaseModel):
    matched: bool
    line: str


# One answer for everything that isn't a match, so that nobody can tell why.
NO_PLAN = Answer(matched=False, line="No plan yet. I'll suggest something if it lines up.")
MATCH = Answer(matched=True, line="You're both up for a plan")


class State(BaseModel):
    """A person's own side, and nothing that depends on the other person."""

    on: bool
    # Until when their own press lasts. None if they have none.
    pressed_until: datetime | None = None
    can_press: bool
    # The first day their own limit allows another press. None if it allows one now.
    press_again_on: date | None = None
