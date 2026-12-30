"""What a booked call is called in the calendar: who it is with, not just "Agara call"."""

import asyncio
from dataclasses import dataclass, replace
from uuid import UUID

from fastapi.testclient import TestClient

from app.calendar.titles import title_of
from app.core.config import Settings
from app.main import create_app
from app.voice.context import Profile
from app.voice.settings import VoiceSettings

from .test_calendar_booking import calendars, google, moment, seen  # noqa: F401

OM, RIYA, DADI = UUID(int=1), UUID(int=2), UUID(int=9)


@dataclass
class Saved:
    nickname: str


class Directory:
    """Om saved Dadi as "Dadi". Om and Riya each have their own account name."""

    async def person(self, owner_id, person_id):
        return Saved("Dadi") if (owner_id, person_id) == (OM, DADI) else None

    async def profile(self, owner_id):
        return Profile({OM: "Om", RIYA: "Riya"}[owner_id], "en-IN")


@dataclass
class Context:
    directory: Directory


def title(person_id: UUID = DADI, **fields) -> str:
    called = replace(moment(**fields), person_id=person_id)
    return asyncio.run(title_of(Context(Directory()), called))


def test_someone_without_the_app_is_named_as_you_saved_them():
    assert title(other_id=None) == "Call with Dadi"


def test_two_people_with_the_app_both_read_their_names():
    # One event is shared by both calendars, so it names both of them.
    assert title() == "Call: Om & Riya"


def test_meeting_in_person_says_meet():
    assert title(other_id=None, way="in_person") == "Meet Dadi"
    assert title(way="in_person") == "Meet: Om & Riya"


def test_someone_who_cannot_be_found_still_gets_a_title():
    assert title(other_id=None, person_id=UUID(int=99)) == "Agara call"


def test_the_booked_event_carries_the_title_in_both_calendars(google):  # noqa: F811
    booking = calendars()

    async def named(_moment):
        return "Call: Om & Riya"

    booking.title_lookup = named
    asyncio.run(booking.book(moment()))
    [om], [riya] = seen(google, "om"), seen(google, "riya")
    assert om["summary"] == riya["summary"] == "Call: Om & Riya"


def test_the_app_names_its_calendar_events(tmp_path):
    settings = Settings(app_env="development", google_client_id="id", google_client_secret="s" * 40)
    voice = VoiceSettings(
        app_env="development", local_files_dir=tmp_path, guest_page=tmp_path / "guest.html"
    )
    app = create_app(settings, voice)
    with TestClient(app):
        lookup = app.state.voice.calendars.title_lookup
    assert lookup.func is title_of
