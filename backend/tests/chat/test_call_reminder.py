"""Someone with no app and no WhatsApp can only be rung. The chat finds a good time for that, and
keeps a reminder for it, which comes back as their call card when it is time."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import UUID

import psycopg
import pytest

from app.db.pool import make_pool
from app.features.moments.models import Window
from app.features.reminders.mine import remind_due
from app.features.reminders.store import PostgresReminders, Reminder
from app.voice.context import NoCalendars

from ..conftest import OM
from .conftest import NANA, cards
from .test_remembers import tell_agent  # noqa: F401


def reminders_for_nana(context) -> list[Reminder]:
    return [r for r in context.reminders.rows.values() if r.person_id == NANA.id]


def test_the_good_time_to_call_is_kept_as_a_reminder(om, plan, context):
    card = plan(om, "Nana se baat karni hai", "Nana")["card"]

    [reminder] = reminders_for_nana(context)
    assert card["kind"] == "call"
    assert card["reminder_id"] == str(reminder.id)
    assert reminder.at == datetime.fromisoformat(card["best_time"])
    assert (reminder.owner_id, reminder.state, reminder.what) == (OM, "pending", "Call Nana")


def test_asking_again_keeps_one_reminder(om, plan, context):
    plan(om, "Nana se baat karni hai", "Nana")
    plan(om, "Nana se baat karni hai", "Nana")

    assert len(reminders_for_nana(context)) == 1


def test_a_new_good_time_takes_the_place_of_the_old_one(om, plan, context):
    in_two_days = datetime.now(UTC) + timedelta(days=2)
    free_at = [in_two_days.replace(hour=6, minute=0, second=0, microsecond=0)]

    class Calendars:
        """Free for half an hour, at whatever time the test says."""

        async def free(self, user_id, windows):
            return [Window(free_at[0], free_at[0] + timedelta(minutes=30))]

    context.calendars = Calendars()
    plan(om, "Nana se baat karni hai", "Nana")
    free_at[0] += timedelta(hours=2)
    card = plan(om, "Nana se baat karni hai", "Nana")["card"]

    pending = [r for r in reminders_for_nana(context) if r.state == "pending"]
    assert [str(r.id) for r in pending] == [card["reminder_id"]]
    assert pending[0].at == free_at[0]


def test_no_good_time_means_no_reminder(om, plan, context):
    class Busy:
        async def free(self, user_id, windows):
            return []

    context.calendars = Busy()

    card = plan(om, "Nana se baat karni hai", "Nana")["card"]

    assert card["best_time"] is None and card["reminder_id"] is None
    assert reminders_for_nana(context) == []


async def test_when_it_is_time_the_call_card_comes_back(om, context):
    due = Reminder(
        owner_id=OM, what="Call Nana", at=datetime.now(UTC) - timedelta(minutes=1),
        person_id=NANA.id,
    )
    await context.reminders.save(due)

    await remind_due(context)

    [card] = cards(om)
    assert (card["kind"], card["nickname"], card["phone"]) == ("call", "Nana", "+919876543210")


def test_postgres_keeps_who_the_reminder_is_for(database_url):
    with psycopg.connect(database_url, autocommit=True) as db:
        db.execute("insert into auth.users values (%s)", (OM,))
    reminder = Reminder(
        owner_id=OM, what="Call Nana", at=datetime.now(UTC) + timedelta(hours=1),
        person_id=NANA.id,
    )

    async def round_trip():
        async with make_pool(database_url) as pool:
            store = PostgresReminders(pool)
            await store.save(reminder)
            return await store.get(OM, reminder.id)

    assert asyncio.run(round_trip()).person_id == NANA.id


def test_a_reminder_that_rang_and_is_moved_still_rings_nana(om, context, tell_agent):  # noqa: F811
    """Row 2 of the 27 Dec list: moved after it rang, it came back without its Call button."""
    rang = Reminder(
        owner_id=OM, what="Call Nana", at=datetime.now(UTC) - timedelta(hours=1),
        state="fired", person_id=NANA.id,
    )
    context.reminders.rows[rang.id] = rang

    card = tell_agent(om, "Move the Nana reminder to Monday", intent="other", day="monday")["card"]

    moved = context.reminders.rows[UUID(card["reminder_id"])]
    assert moved.id != rang.id and moved.state == "pending"
    assert moved.person_id == NANA.id
    # And when Monday comes, it is Nana's call card again, with her number.
    context.reminders.rows[moved.id] = replace(moved, at=datetime.now(UTC) - timedelta(seconds=1))
    asyncio.run(remind_due(context))
    assert (cards(om)[-1]["kind"], cards(om)[-1]["nickname"]) == ("call", "Nana")


class OwnCalendar(NoCalendars):
    """Om's calendar. What is in it makes him busy, as Google says too."""

    def __init__(self):
        self.kept, self.gone, self.is_down = {}, {}, False

    async def free(self, user_id, windows):
        for start in self.kept.values():
            end = start + timedelta(minutes=20)
            windows = [w for w in windows if w.end <= start or w.start >= end]
        return windows

    async def keep_own(self, user_id, key, title, start, adds=True):
        if self.is_down:
            raise RuntimeError("down")
        if not adds and key not in self.gone:
            return False
        self.kept[key] = start
        return True

    async def remove_own(self, user_id, key):
        if key in self.kept:
            self.gone[key] = self.kept.pop(key)


@pytest.fixture
def calendar(context):
    context.calendars = OwnCalendar()
    return context.calendars


def call_nana(plan, om, at="16:00"):
    return plan(om, f"set a call with Nana tomorrow at {at}", "Nana", day="tomorrow", at=at)["card"]


def test_a_time_they_name_goes_into_their_calendar(om, plan, calendar):
    card = call_nana(plan, om)
    assert card["kept_in"] == "calendar"
    assert calendar.kept == {UUID(card["reminder_id"]): datetime.fromisoformat(card["best_time"])}


def test_a_time_we_suggest_is_only_a_reminder(om, plan, calendar):
    card = plan(om, "Nana se baat karni hai", "Nana")["card"]
    assert card["kept_in"] == "reminders" and calendar.kept == {}


def test_asking_again_moves_the_call_and_never_doubles_it(om, plan, calendar, context):
    first = call_nana(plan, om)
    # Their own entry makes them busy then, and is no reason to refuse.
    assert call_nana(plan, om)["best_time"] == first["best_time"]
    near = call_nana(plan, om, "16:10")
    assert near["kept_in"] == "calendar" and len(calendar.kept) == 1
    assert UUID(near["reminder_id"]) in calendar.kept
    # The earlier card no longer says that it is there.
    assert cards(om)[0]["kept_in"] is None
    # And back to the first time, which was removed on the way.
    assert call_nana(plan, om)["kept_in"] == "calendar" and len(calendar.kept) == 1


def test_the_calendar_follows_the_reminder(om, plan, calendar):
    address = f"/v1/reminders/{call_nana(plan, om)['reminder_id']}"
    om.delete(address)
    assert calendar.kept == {} and cards(om)[-1]["kept_in"] is None
    om.post(f"{address}/back")
    assert len(calendar.kept) == 1 and cards(om)[-1]["kept_in"] == "calendar"
    om.post(f"{address}/done")  # they rang early
    assert calendar.kept == {}


def test_a_calendar_that_is_down_still_leaves_a_reminder(om, plan, calendar, context):
    calendar.is_down = True
    assert call_nana(plan, om)["kept_in"] == "reminders"
    assert len(reminders_for_nana(context)) == 1
