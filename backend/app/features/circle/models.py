"""Someone in a person's circle, as they added them."""

from dataclasses import dataclass, field
from datetime import datetime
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
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=now)

    def as_person(self) -> Person:
        """The same person, as the chat and voice notes know them."""
        return Person(
            id=self.id,
            nickname=self.nickname,
            language=self.language,
            gender=self.gender,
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
