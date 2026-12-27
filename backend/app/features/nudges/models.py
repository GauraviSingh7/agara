from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class NudgeState(StrEnum):
    pending = "pending"
    opened = "opened"
    acted = "acted"
    dismissed = "dismissed"


class Nudge(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    owner_id: UUID
    person_id: UUID
    person_name: str
    reason: str
    created_at: datetime
    state: NudgeState = NudgeState.pending
    # True when the user asked for it ("remind me to call Dadi"). Only unasked ones
    # count toward the daily limit.
    asked: bool = False


class NudgeView(BaseModel):
    id: UUID
    person_name: str
    reason: str
    created_at: datetime
    state: NudgeState
