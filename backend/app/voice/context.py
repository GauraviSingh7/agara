"""What the voice half needs from the rest of the app, in one place.

People and profiles belong to other features, so they are reached through `Directory`. The
signed-in user comes from the shared login through `signed_in_user`. See docs/voice-guest.md.
"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field, replace
from datetime import datetime, time, tzinfo
from typing import TYPE_CHECKING, Annotated, Protocol
from uuid import UUID
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException, Request

from app.core.rhythm import Rhythm
from app.features.alerts.store import AlertStore, MemoryAlerts
from app.features.board.store import Board, MemoryBoard
from app.features.home.offers import MemoryOffers, Offers

from .files import Files
from .pipeline import Speech
from .sarvam import Gender
from .settings import VoiceSettings

if TYPE_CHECKING:
    from app.agent.understand import Reader
    from app.calendar.events import CalendarEvent
    from app.features.chat.queries import ChatStore
    from app.features.guest.attempts import WrongGuesses
    from app.features.guest.queries import GuestLinkStore
    from app.features.memories.store import MemoryStore
    from app.features.moments.allowed import AllowedStore
    from app.features.moments.models import Moment, Window
    from app.features.moments.queries import MomentStore
    from app.features.moments.weekly_store import WeeklyStore
    from app.features.reminders.store import ReminderStore
    from app.features.suggestions.context import Suggestions
    from app.features.thoughts.models import Thought
    from app.features.thoughts.queries import ThoughtStore

INDIA = ZoneInfo("Asia/Kolkata")


@dataclass(frozen=True)
class Person:
    """Someone in the owner's circle."""

    id: UUID
    nickname: str
    language: str
    # As the person set it, and never guessed from a name. Without it, Mayura picks one.
    gender: Gender | None = None
    # Their WhatsApp number with its country code, if known. Links then open on their chat.
    whatsapp_phone: str | None = None
    # Their account, once both have agreed to be linked. Requests then go to their own chat.
    user_id: UUID | None = None
    # False for someone with a basic phone. They are called, and never sent a link.
    has_whatsapp: bool = True
    # The number to call, if it isn't the WhatsApp one.
    phone: str | None = None
    time_zone: tzinfo = INDIA
    # How often the owner would like to talk to them.
    rhythm: Rhythm = Rhythm.weekly


@dataclass(frozen=True)
class Profile:
    """The signed-in user, as a guest may see them."""

    name: str
    language: str
    photo_url: str | None = None
    gender: Gender | None = None
    # With its country code. A guest sees it only on links where the user chose to share it.
    phone: str | None = None
    time_zone: tzinfo = INDIA
    # From and until when their agent leaves them alone. It may pass midnight.
    quiet_hours: tuple[time, time] | None = None


class Directory(Protocol):
    async def person(self, owner_id: UUID, person_id: UUID) -> Person | None:
        """The person, only if they are in this owner's circle."""

    async def people(self, owner_id: UUID) -> list[Person]: ...

    async def profile(self, owner_id: UUID) -> Profile: ...


class Calendars(Protocol):
    """Both people's calendars. Nobody learns what the other person is busy with."""

    async def free(self, user_id: UUID, windows: "list[Window]") -> "list[Window]":
        """The parts of these windows when the user is free. All of them, for someone who has not
        connected a calendar."""

    async def book(self, moment: "Moment") -> str | None:
        """Add an agreed moment to the calendars. Returns its Meet link, if it has one."""

    async def cancel(self, moment: "Moment") -> None:
        """Take a booked moment out of the calendars again. `moment` is as it was when booked."""

    async def dropped(self, moment: "Moment") -> dict[UUID, str]:
        """Who took a booked moment out of their own calendar themselves, and a mark of when."""

    async def put_back(self, user_id: UUID, moment: "Moment") -> None:
        """Undo that, for someone who wants to keep it."""

    async def events(self, user_id: UUID, span: "Window") -> "list[CalendarEvent] | None":
        """What is in this person's own calendar, and only ever shown to them. None if they have
        not connected one."""

    async def keep_own(
        self, user_id: UUID, key: UUID, title: str, start: datetime, adds: bool = True
    ) -> bool:
        """Add, move or bring back an entry for this person alone. True if it is there now."""

    async def remove_own(self, user_id: UUID, key: UUID) -> None: ...


class NoCalendars:
    """Until a calendar is connected: everyone is free, and people paste a link themselves."""

    async def free(self, user_id, windows):
        return windows

    async def book(self, moment):
        return None

    async def cancel(self, moment):
        return None

    async def dropped(self, moment):
        return {}

    async def put_back(self, user_id, moment):
        return None

    async def events(self, user_id, span):
        return None

    async def keep_own(self, user_id, key, title, start, adds=True):
        return False

    async def remove_own(self, user_id, key):
        return None


def _memory_weekly() -> "WeeklyStore":
    from app.features.moments.weekly_store import MemoryWeekly

    return MemoryWeekly()


ReplyHook = Callable[["Thought"], Awaitable[None]]
AskHook = Callable[["Moment"], Awaitable[None]]


@dataclass
class VoiceContext:
    settings: VoiceSettings
    speech: Speech | None
    # Understands sentences in the chat. None without a Sarvam key, and people then tap a name.
    reader: "Reader | None"
    files: Files
    thoughts: "ThoughtStore"
    guest_links: "GuestLinkStore"
    wrong_guesses: "WrongGuesses"
    moments: "MomentStore"
    # Whose requests a person's agent may agree to by itself.
    allowed: "AllowedStore"
    chat: "ChatStore"
    reminders: "ReminderStore"
    directory: Directory
    offers: Offers = field(default_factory=MemoryOffers)
    # Films, books and outings to share with someone.
    board: Board = field(default_factory=MemoryBoard)
    # The bell: who linked with you, and what was put on a board you see.
    alerts: AlertStore = field(default_factory=MemoryAlerts)
    # What people said about others in their circle. None without a key to encrypt it.
    memories: "MemoryStore | None" = None
    # Places for two to meet, and each one's tastes. None without a key to encrypt their needs.
    suggestions: "Suggestions | None" = None
    # Calls that come back every week.
    weekly: "WeeklyStore" = field(default_factory=_memory_weekly)
    calendars: Calendars = field(default_factory=NoCalendars)
    # Called once a guest's reply has its written words, for example to read a time from it.
    on_reply: list[ReplyHook] = field(default_factory=list)
    # Called once someone with the app has been asked, so that their agent can answer for them.
    on_ask: list[AskHook] = field(default_factory=list)


class ReadOnce(Directory):
    """The same directory, for one request. Many cards name the same few people, and each look at
    the database is a trip there and back."""

    def __init__(self, directory: Directory):
        self._directory = directory
        self._people: dict[UUID, list[Person]] = {}
        self._others: dict[tuple[UUID, UUID], Person | None] = {}
        self._profiles: dict[UUID, Profile] = {}
        # Cards are shown side by side, and only the first of them should ask.
        self._lock = asyncio.Lock()

    async def person(self, owner_id: UUID, person_id: UUID) -> Person | None:
        for person in await self.people(owner_id):
            if person.id == person_id:
                return person
        async with self._lock:
            key = (owner_id, person_id)
            if key not in self._others:
                self._others[key] = await self._directory.person(owner_id, person_id)
            return self._others[key]

    async def people(self, owner_id: UUID) -> list[Person]:
        async with self._lock:
            if owner_id not in self._people:
                self._people[owner_id] = await self._directory.people(owner_id)
            return list(self._people[owner_id])

    async def profile(self, owner_id: UUID) -> Profile:
        async with self._lock:
            if owner_id not in self._profiles:
                self._profiles[owner_id] = await self._directory.profile(owner_id)
            return self._profiles[owner_id]


def get_context(request: Request) -> VoiceContext:
    ctx = request.app.state.voice
    return replace(ctx, directory=ReadOnce(ctx.directory))


async def signed_in_user() -> UUID:
    """Replaced by the shared login in `install_voice`. Refuses everyone until then."""
    raise HTTPException(401, "Please sign in first.")


Context = Annotated[VoiceContext, Depends(get_context)]
Owner = Annotated[UUID, Depends(signed_in_user)]
