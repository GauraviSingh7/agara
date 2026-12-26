"""The scheduler's "who to call" pick turns up as a CallCard in the chat."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from app.core.rhythm import PersonRhythm, Rhythm
from app.features.nudges import queries as nudge_queries
from app.features.nudges.service import create_nudge
from app.scheduler.nudge_job import nudge_into_chat
from app.scheduler.tick import nudge_everyone

from ..conftest import DADI, OM, RIYA
from .conftest import cards

TZ = ZoneInfo("Asia/Kolkata")
FREE = datetime(2026, 12, 25, 10, 0, tzinfo=TZ)  # the mock calendar is free 9-13


@pytest.fixture(autouse=True)
def _clean_nudges():
    nudge_queries.clear()
    yield
    nudge_queries.clear()


async def test_a_pick_in_a_free_moment_shows_as_a_call_card(context, om):
    result = await nudge_into_chat(context, OM, FREE)

    assert result["nudge_id"] is not None
    [card] = cards(om)
    assert card["kind"] == "call"
    # Someone from Om's own circle, so the card can show their name.
    assert card["nickname"] in {"Dadi", "Riya", "Nana"}
    assert card["nickname"] == result["picked_person"]


@pytest.mark.parametrize(
    "when",
    [
        datetime(2026, 12, 25, 13, 30, tzinfo=TZ),  # busy in the mock calendar
        datetime(2026, 12, 25, 23, 30, tzinfo=TZ),  # quiet hours
    ],
)
async def test_nothing_is_said_when_busy_or_late(context, om, when):
    result = await nudge_into_chat(context, OM, when)

    assert result["nudge_id"] is None
    assert cards(om) == []


async def test_one_call_card_a_day_however_many_ticks(context, om):
    for minutes in (0, 15, 30, 45):
        await nudge_into_chat(context, OM, FREE.replace(minute=minutes))

    assert len(cards(om)) == 1


async def test_a_reminder_they_asked_for_does_not_use_up_the_day(context, om):
    dadi = PersonRhythm(person_id=DADI.id, name="Dadi", rhythm=Rhythm.weekly)
    create_nudge(OM, dadi, "you asked to be reminded", FREE.replace(hour=9), asked=True)

    result = await nudge_into_chat(context, OM, FREE)

    assert result["nudge_id"] is not None


async def test_one_round_nudges_everyone(context, om, riya):
    await nudge_everyone(context, [OM, RIYA], FREE)

    assert len(cards(om)) == 1
    assert len(cards(riya)) == 1


async def test_one_person_failing_does_not_stop_the_round(context, om, riya, monkeypatch):
    people = context.directory.people

    async def broken_for_om(owner_id):
        if owner_id == OM:
            raise RuntimeError("database restarting")
        return await people(owner_id)

    monkeypatch.setattr(context.directory, "people", broken_for_om)
    await nudge_everyone(context, [OM, RIYA], FREE)

    assert cards(om) == []
    assert len(cards(riya)) == 1


async def test_a_new_day_brings_a_new_card(context, om):
    await nudge_into_chat(context, OM, FREE)
    await nudge_into_chat(context, OM, FREE.replace(day=26))

    assert len(cards(om)) == 2
