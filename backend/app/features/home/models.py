from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.features.moments.models import Way


class PersonOut(BaseModel):
    id: UUID
    nickname: str
    # When they talk next, if that is agreed.
    next_call: datetime | None


class CallOut(BaseModel):
    moment_id: UUID
    nickname: str
    start: datetime
    minutes: int
    way: Way
    # On the phone, the one who asked is the one who rings.
    is_mine: bool
    join_url: str | None


class ReminderOut(BaseModel):
    id: UUID
    what: str
    at: datetime | None


class HomeOut(BaseModel):
    people: list[PersonOut]
    next_call: CallOut | None
    reminders: list[ReminderOut]
