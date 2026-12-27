"""The scheduler's "who to call" pick turns up as a CallCard in the chat."""

from dataclasses import replace
from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.core.rhythm import PersonRhythm, Rhythm
from app.features.auth.models import Account
from app.features.auth.queries import MemoryAccounts
from app.features.calls import talks
from app.features.moments.models import Window
from app.features.nudges.service import create_nudge
from app.scheduler.nudge_job import nudge_into_chat
from app.scheduler.tick import nudge_everyone

from ..conftest import DADI, OM, RIYA
from .conftest import cards

TZ = ZoneInfo("Asia/Kolkata")
FREE = datetime(2026, 12, 25, 10, 0, tzinfo=TZ)


def account(user_id=OM, zone="Asia/Kolkata", quiet_from=time(22), quiet_until=time(8)):
    """Someone who finished setting up, with the quiet hours and zone they chose."""
    return Account(
        user_id=user_id, name="Om", agent_name="Buddy", language="en-IN", gender=None,
        phone=None, time_zone=zone, quiet_from=quiet_from, quiet_until=quiet_until,
        sarvam_agreed_at=datetime(2026, 12, 1, tzinfo=UTC),
    )


OM_ACCOUNT = account()


class Busy:
    """A real calendar, with these hours taken."""

    def __init__(self, start, end):
        self.start, self.end = start, end

    async def free(self, user_id, windows):
        found = []
        for window in windows:
            if window.start < self.start:
                found.append(Window(window.start, min(window.end, self.start)))
            if window.end > self.end:
                found.append(Window(max(window.start, self.end), window.end))
        return found


@pytest.fixture
def accounts():
    store = MemoryAccounts()
    store.rows = {OM: OM_ACCOUNT, RIYA: account(RIYA)}
    return store


async def test_a_pick_in_a_free_moment_shows_as_a_call_card(context, om):
    result = await nudge_into_chat(context, OM_ACCOUNT, FREE)

    assert result["nudge_id"] is not None
    [card] = cards(om)
    assert card["kind"] == "call"
    # Someone from Om's own circle, so the card can show their name.
    assert card["nickname"] in {"Dadi", "Riya", "Nana"}
    assert card["nickname"] == result["picked_person"]
    # So the Call button can say who was rung, and which suggestion it answered.
    assert card["person_id"] == result["picked_person_id"]
    assert card["nudge_id"] == result["nudge_id"]


@pytest.mark.parametrize(
    "when",
    [
        datetime(2026, 12, 25, 13, 30, tzinfo=TZ),  # in a meeting
        datetime(2026, 12, 25, 12, 50, tzinfo=TZ),  # ten minutes before it
        datetime(2026, 12, 25, 23, 30, tzinfo=TZ),  # quiet hours
    ],
)
async def test_nothing_is_said_when_busy_or_late(context, om, when):
    context.calendars = Busy(when.replace(hour=13, minute=0), when.replace(hour=14, minute=30))
    result = await nudge_into_chat(context, OM_ACCOUNT, when)

    assert result["nudge_id"] is None
    assert cards(om) == []


async def test_one_call_card_a_day_however_many_ticks(context, om):
    for minutes in (0, 15, 30, 45):
        await nudge_into_chat(context, OM_ACCOUNT, FREE.replace(minute=minutes))

    assert len(cards(om)) == 1


async def test_a_reminder_they_asked_for_does_not_use_up_the_day(context, om):
    dadi = PersonRhythm(person_id=DADI.id, name="Dadi", rhythm=Rhythm.weekly)
    await create_nudge(OM, dadi, "you asked to be reminded", FREE.replace(hour=9), asked=True)

    result = await nudge_into_chat(context, OM_ACCOUNT, FREE)

    assert result["nudge_id"] is not None


async def test_a_new_day_brings_a_new_card(context, om):
    await nudge_into_chat(context, OM_ACCOUNT, FREE)
    await nudge_into_chat(context, OM_ACCOUNT, FREE.replace(day=26))

    assert len(cards(om)) == 2


# -- Their own quiet hours and time zone, from setting up their agent ---------
async def test_their_own_quiet_hours_are_kept(context, om):
    # Free in the calendar, and outside the default 22:00-08:00, but Om chose quiet mornings.
    mornings = account(quiet_from=time(9), quiet_until=time(12, 30))

    result = await nudge_into_chat(context, mornings, FREE)

    assert result["nudge_id"] is None
    assert cards(om) == []


async def test_quiet_hours_can_end_at_half_past(context, om):
    until_half_past_ten = account(quiet_from=time(22), quiet_until=time(10, 30))

    assert (await nudge_into_chat(context, until_half_past_ten, FREE))["nudge_id"] is None
    later = FREE.replace(minute=45)
    assert (await nudge_into_chat(context, until_half_past_ten, later))["nudge_id"] is not None


async def test_their_own_time_zone_decides_the_hour(context, om):
    in_london = account(zone="Europe/London")
    # 10:00 in India is 04:30 in London: quiet there, so nothing.
    assert (await nudge_into_chat(context, in_london, FREE))["nudge_id"] is None
    # 15:30 in India is 10:00 in London: free and awake.
    afternoon = datetime(2026, 12, 25, 15, 30, tzinfo=TZ)
    assert (await nudge_into_chat(context, in_london, afternoon))["nudge_id"] is not None


async def test_a_time_zone_we_dont_know_falls_back_instead_of_crashing(context, om):
    unknown_zone = account(zone="Mars/Olympus_Mons")

    result = await nudge_into_chat(context, unknown_zone, FREE)

    # Treated as India, the default, where 10:00 is a free moment.
    assert result["nudge_id"] is not None


# -- A round over several people ----------------------------------------------
async def test_one_round_nudges_everyone(context, accounts, om, riya):
    await nudge_everyone(context, accounts, [OM, RIYA], FREE)

    assert len(cards(om)) == 1
    assert len(cards(riya)) == 1


async def test_someone_who_has_not_finished_setting_up_is_skipped(context, accounts, om, riya):
    del accounts.rows[RIYA]

    await nudge_everyone(context, accounts, [OM, RIYA], FREE)

    assert len(cards(om)) == 1
    assert context.chat.rows and all(m.owner_id == OM for m in context.chat.rows.values())


async def test_one_person_failing_does_not_stop_the_round(
    context, accounts, om, riya, monkeypatch
):
    people = context.directory.people

    async def broken_for_om(owner_id):
        if owner_id == OM:
            raise RuntimeError("database restarting")
        return await people(owner_id)

    monkeypatch.setattr(context.directory, "people", broken_for_om)
    await nudge_everyone(context, accounts, [OM, RIYA], FREE)

    assert cards(om) == []
    assert len(cards(riya)) == 1


async def test_without_a_calendar_only_quiet_hours_count(context, om):
    lunch = FREE.replace(hour=13, minute=30)
    assert (await nudge_into_chat(context, OM_ACCOUNT, lunch))["nudge_id"] is not None


async def test_each_person_has_their_own_rhythm(context, circles):
    monthly = replace(DADI, rhythm=Rhythm.monthly)
    circles[OM] = [monthly]
    await talks.store().record(OM, DADI.id, FREE - timedelta(days=10))
    assert (await nudge_into_chat(context, OM_ACCOUNT, FREE))["nudge_id"] is None

    circles[OM] = [replace(monthly, rhythm=Rhythm.weekly)]
    assert (await nudge_into_chat(context, OM_ACCOUNT, FREE))["nudge_id"] is not None
