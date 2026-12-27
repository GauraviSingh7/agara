from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.features.moments.models import Way
from app.features.moments.place_out import PlaceOut


class FreeNowOut(BaseModel):
    person_id: UUID
    until: datetime
    together_until: datetime | None


class PersonOut(BaseModel):
    id: UUID
    nickname: str
    # Both have the app and have linked each other.
    has_app: bool
    # When they talk next, if that is agreed.
    next_call: datetime | None
    # How that one is, and where if it is in person. Both None when nothing is agreed.
    way: Way | None
    place: PlaceOut | None


class CallOut(BaseModel):
    moment_id: UUID
    nickname: str
    start: datetime
    minutes: int
    way: Way
    place: PlaceOut | None
    # On the phone, the one who asked is the one who rings.
    is_mine: bool
    join_url: str | None


class ReminderOut(BaseModel):
    id: UUID
    what: str
    at: datetime | None
    next_free: bool


class HomeOut(BaseModel):
    people: list[PersonOut]
    next_call: CallOut | None
    reminders: list[ReminderOut]
