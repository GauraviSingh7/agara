"""The cards around the chat show what is really there, from each person's own side."""

from datetime import timedelta
from uuid import UUID

import pytest
from fastapi.testclient import TestClient

from app.features.home.api import router
from app.features.moments.models import Moment, Window, expiry_of, now
from app.features.reminders.store import Reminder
from app.voice.context import Person

from .conftest import DADI, OM, RIYA

RIYA_FRIEND = Person(UUID(int=13), "Riya", "en-IN", user_id=RIYA)
OM_FRIEND = Person(UUID(int=21), "Omi", "en-IN", user_id=OM)


@pytest.fixture
def home(app, context):
    context.directory.circles = {OM: [DADI, RIYA_FRIEND], RIYA: [OM_FRIEND]}
    app.include_router(router)
    clients = {OM: "1", RIYA: "2"}
    return lambda user: TestClient(app, headers={"x-user": clients[user]}).get("/v1/home").json()


async def agreed(context, days, **fields):
    start = now() + timedelta(days=days)
    asked = dict(asker_id=OM, person_id=RIYA_FRIEND.id, other_id=RIYA, way="meet") | fields
    moment = Moment(
        **asked,
        minutes=20,
        windows=[Window(start, start + timedelta(hours=1))],
        options=[start],
        expires_at=expiry_of([start]),
    )
    await context.moments.add(moment)
    await context.moments.agree(moment.id, start)
    return await context.moments.get(moment.id)


def test_it_is_empty_at_first(home):
    shown = home(OM)
    assert [person["nickname"] for person in shown["people"]] == ["Dadi", "Riya"]
    assert shown["next_call"] is None and shown["reminders"] == []


async def test_both_see_the_soonest_call_under_their_own_name_for_each_other(home, context):
    with_dadi = dict(person_id=DADI.id, other_id=None, way="phone")
    await agreed(context, 3)
    later = await agreed(context, 2, **with_dadi)
    soonest = await agreed(context, 1)
    mine, hers = home(OM), home(RIYA)
    assert mine["next_call"]["moment_id"] == hers["next_call"]["moment_id"] == str(soonest.id)
    assert (mine["next_call"]["nickname"], mine["next_call"]["is_mine"]) == ("Riya", True)
    assert (hers["next_call"]["nickname"], hers["next_call"]["is_mine"]) == ("Omi", False)
    calls = {person["nickname"]: person["next_call"] for person in mine["people"]}
    assert calls["Dadi"][:16] == later.chosen_start.isoformat()[:16]
    # Riya has the soonest of her two.
    assert calls["Riya"] == mine["next_call"]["start"]
    # What Om has planned with Dadi is not Riya's to see.
    assert "Dadi" not in str(hers)


async def test_someone_who_left_the_circle_is_not_named(home, context):
    await agreed(context, 1)
    context.directory.circles[OM].remove(RIYA_FRIEND)
    assert home(OM)["next_call"] is None


async def test_home_shows_which_reminders_wait_for_free_time(home, context):
    waiting = Reminder(owner_id=OM, what="call Dadi", next_free=True)
    await context.reminders.save(waiting)
    assert home(OM)["reminders"][0]["next_free"]
    await context.reminders.mark_fired(waiting.id)
    assert not home(OM)["reminders"][0]["next_free"]


async def test_reminders_are_only_your_own(home, context):
    await context.reminders.save(Reminder(owner_id=OM, what="buy milk"))
    assert [reminder["what"] for reminder in home(OM)["reminders"]] == ["buy milk"]
    assert home(RIYA)["reminders"] == []
