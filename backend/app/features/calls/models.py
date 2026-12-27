from datetime import datetime
from enum import StrEnum
from uuid import UUID, uuid4

from pydantic import BaseModel, Field


class CallChannel(StrEnum):
    phone = "phone"
    whatsapp = "whatsapp"


class CallLog(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    owner_id: UUID
    person_id: UUID
    person_name: str
    channel: CallChannel
    started_at: datetime
    talked: bool | None = None


class StartCallRequest(BaseModel):
    """Who to ring. Their number comes from their own details, never from the request."""

    person_id: UUID
    channel: CallChannel = CallChannel.phone
    nudge_id: UUID | None = None


class StartCallResponse(BaseModel):
    call_id: UUID
    link: str


class FreeUntil(BaseModel):
    """None when we can't be sure, and the note then names no time."""

    free_until: datetime | None
