from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid4

from pydantic import AwareDatetime, BaseModel

from app.features.moments.models import Way
from app.features.moments.place_out import PlaceOut
from app.features.thoughts.models import SeenThought, now


@dataclass(frozen=True)
class GuestLink:
    """Opens one thought, and nothing else. The token itself is never stored."""

    token_hash: str
    owner_id: UUID
    thought_id: UUID
    expires_at: datetime
    revoked_at: datetime | None = None
    # The guest may see the sender's number and call them.
    share_phone: bool = False
    # Also counts answers that were deleted since.
    replies_taken: int = 0
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=now)


class ShareOut(BaseModel):
    url: str
    message: str
    whatsapp_url: str
    # WhatsApp opens on this person's chat, so there is nobody to pick.
    opens_chat: bool
    expires_at: datetime
    # The sender's own number, if they have one they could share. Not for a meeting.
    my_phone: str | None


class LinkIn(BaseModel):
    share_phone: bool


class GuestMoment(BaseModel):
    """The question that came with the thought: when can we talk, or meet?"""

    minutes: int
    way: Way
    # Only for in_person, from the guest's side: my_home is their own.
    place: PlaceOut | None
    # Times still on offer. Empty once one is chosen, or none suited, or all have passed.
    options: list[datetime]
    chosen_start: datetime | None
    # None suited, so the page asks for a better time in their own words.
    none_suited: bool
    join_url: str | None


class TimeIn(BaseModel):
    # Empty when none of the times suit.
    start: AwareDatetime | None


class GuestThought(SeenThought):
    """All a guest can see. No IDs, and no other thoughts."""

    from_name: str
    from_photo_url: str | None
    # Only when the sender chose to share it on this link.
    from_phone: str | None
    nickname: str
    # Their own, for the page around the words, which may have been sent in another one this once.
    page_language: str
    sent_at: datetime
    replied: bool
    moment: GuestMoment | None


class ReplyOut(BaseModel):
    received: bool = True
