"""Before and after a meeting: a reminder in time to set out, "Did you two meet?" a little later,
and "Up next" without what is over."""

from dataclasses import replace
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.agent.replies import says_they_talked
from app.features.home.api import router
from app.features.moments.models import Place
from app.scheduler.after_call import ask_after_calls
from app.scheduler.before_call import remind_before_calls

from ..conftest import OM, RIYA
from .conftest import cards
from .test_ask_after_call import ago, call, talked
from .test_before_call import agreed_call, moment_cards, soon


def meeting(moment, place=None):
    return replace(moment, way="in_person", join_url=None, place=place or Place("open"))


async def test_a_meeting_is_shown_again_an_hour_before(context, om, riya):
    await context.moments.add(meeting(agreed_call(soon(55))))
    await remind_before_calls(context, [OM, RIYA], datetime.now(UTC))
    assert len(moment_cards(om)) == len(moment_cards(riya)) == 1


async def test_a_call_is_not_shown_that_early(context, om):
    await context.moments.add(agreed_call(soon(55)))
    await remind_before_calls(context, [OM], datetime.now(UTC))
    assert moment_cards(om) == []


@pytest.mark.parametrize("over_for, asked", [(10, False), (35, True)])
async def test_they_are_asked_if_they_met_half_an_hour_after(context, om, over_for, asked):
    await context.moments.add(meeting(call(ago(90 + over_for), minutes=90)))
    await ask_after_calls(context, [OM], datetime.now(UTC))
    assert [card["way"] for card in talked(om)] == (["in_person"] if asked else [])


@pytest.mark.parametrize("way", ["meet", "in_person"])
async def test_a_four_hour_one_is_asked_about(context, om, way):
    moment = call(ago(275), minutes=240)
    await context.moments.add(meeting(moment) if way == "in_person" else moment)
    await ask_after_calls(context, [OM], datetime.now(UTC))
    assert len(talked(om)) == 1


async def test_a_call_that_is_over_is_not_up_next(app, context):
    app.include_router(router)
    await context.moments.add(call(ago(60), minutes=20))
    client = TestClient(app, headers={"x-user": "1"})
    shown = client.get("/v1/home").json()
    assert shown["next_call"] is None
    assert all(person["next_call"] is None for person in shown["people"])


async def test_up_next_shows_the_place_from_each_side(app, context):
    app.include_router(router)
    await context.moments.add(meeting(agreed_call(soon(60)), Place("my_home")))
    for user, kind in (("1", "my_home"), ("2", "their_home")):
        shown = TestClient(app, headers={"x-user": user}).get("/v1/home").json()["next_call"]
        assert (shown["way"], shown["place"]["kind"]) == ("in_person", kind)


async def test_asking_when_is_next_skips_what_is_over(context, om, say):
    await context.moments.add(call(ago(60), minutes=20))
    card = say(om, "When is my next call?", None).json()[1]["card"]
    assert card == {"kind": "help", "why": "no_calls"} and len(cards(om)) == 1


@pytest.mark.parametrize(
    "said, met",
    [
        ("Yes, we met", True),
        ("haan mile", True),
        ("हाँ मिले", True),
        ("we didn't meet", False),
        ("nahi mile", False),
    ],
)
def test_the_typed_answer(said, met):
    assert says_they_talked(said) is met


async def test_the_people_rows_say_how_the_next_one_is(app, context):
    app.include_router(router)
    await context.moments.add(meeting(agreed_call(soon(60)), Place("named", "Blue Tokai")))
    rows = TestClient(app, headers={"x-user": "1"}).get("/v1/home").json()["people"]
    how = {row["nickname"]: (row["way"], row["place"] and row["place"]["words"]) for row in rows}
    assert how["Riya"] == ("in_person", "Blue Tokai") and how["Dadi"] == (None, None)
