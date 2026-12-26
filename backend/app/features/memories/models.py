"""What someone told their agent about a person, in their own words."""

from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.agent.times import When
from app.features.moments.models import now

# good_time and bad_time are used to pick times. A note is only shown when they ask for it.
Kind = Literal["good_time", "bad_time", "note"]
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
