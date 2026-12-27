"""Someone in a person's circle, as they added them."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal
from uuid import UUID, uuid4

from pydantic import BaseModel

from app.core.rhythm import Rhythm
from app.features.moments.models import now
from app.voice.context import Person
from app.voice.sarvam import Gender


@dataclass(frozen=True)
class Added:
    owner_id: UUID
    nickname: str
    language: str
    gender: Gender | None
    phone: str | None
    has_whatsapp: bool
    rhythm: Rhythm
    # Their account, once both have agreed to be linked. Only `links_store` changes it.
    linked_id: UUID | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=now)

    def as_person(self) -> Person:
        """The same person, as the chat and voice notes know them."""
        return Person(
            id=self.id,
            nickname=self.nickname,
            language=self.language,
            gender=self.gender,
            user_id=self.linked_id,
            whatsapp_phone=self.phone if self.has_whatsapp else None,
            has_whatsapp=self.has_whatsapp,
            phone=self.phone,
            rhythm=self.rhythm,
        )


class PersonIn(BaseModel):
    nickname: str
    language: str
    gender: Gender | None = None
    phone: str | None = None
    has_whatsapp: bool = True
    rhythm: Rhythm = Rhythm.weekly


class PersonOut(PersonIn):
    id: UUID


class InviteOut(BaseModel):
    """Shown once. Only a hash of it is kept."""

    url: str
    whatsapp_url: str
    expires_at: datetime


class InvitedBy(BaseModel):
    name: str


class LinkOut(BaseModel):
    person_id: UUID
    nickname: str
    # invited: nobody has answered yet. answered: somebody did, and you say whether it is them.
    # waiting: you answered theirs, and they have not confirmed yet.
    state: Literal["invited", "answered", "waiting", "linked"]
    # Who answered, by the name of their account, and what to confirm.
    answered_name: str | None = None
    invite_id: UUID | None = None
