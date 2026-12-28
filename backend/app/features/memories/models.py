"""What someone told their agent about a person, in their own words."""

from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.agent.times import When
from app.features.moments.models import now

# good_time and bad_time are used to pick times. A note is only shown when they ask for it.
# "written" is a note they wrote themselves, in the Notes on their home page: not the agent's guess.
Kind = Literal["good_time", "bad_time", "note", "written"]
# The kinds that are used to pick times.
TIMES: tuple[Kind, ...] = ("good_time", "bad_time")
# The kinds that are only words, and are never used for anything but being read.
WORDS: tuple[Kind, ...] = ("note", "written")
LONGEST_FACT = 200


class Fact(BaseModel):
    model_config = ConfigDict(frozen=True)

    owner_id: UUID
    person_id: UUID
    kind: Kind
    words: str = Field(min_length=1, max_length=LONGEST_FACT)
    # The hours and days it is about, in any week. Empty for a note.
    when: When = When()
    id: UUID = Field(default_factory=uuid4)
    created_at: datetime = Field(default_factory=now)


class MemoryOut(BaseModel):
    """One thing they told their agent, and who it is about."""

    memory_id: UUID
    person_id: UUID
    nickname: str
    kind: Kind
    words: str
    created_at: datetime


class NoteIn(BaseModel):
    """A note someone writes themselves about a person in their circle, in their own words."""

    person_id: UUID
    words: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True, min_length=1, max_length=LONGEST_FACT, pattern=r"^[^\x00]*$"
        ),
    ]
