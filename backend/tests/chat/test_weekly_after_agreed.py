"""Next week's call is asked for once this week's agreed call is over, whatever other times this
week's request had offered. Said on a Sunday, "every Sunday" offers today and next Sunday: once
today's is agreed and over, next Sunday's unused time must not hold the next week back."""

import asyncio
from datetime import timedelta

from app.features.moments.models import Moment, Window, now
from app.features.moments.weekly import ask_for_next_week
from app.features.moments.weekly_store import WeeklyCall

from ..conftest import OM, RIYA
from .conftest import RIYA_FRIEND


def weekly_call(context, first: Moment) -> WeeklyCall:
    weekly = WeeklyCall(
        owner_id=OM, person_id=RIYA_FRIEND.id, minutes=first.minutes, way="meet",
        moment_id=first.id,
    )
    asyncio.run(context.weekly.save(weekly))
    asyncio.run(context.moments.add(first))
    return weekly


def first_request(start, options, state="agreed") -> Moment:
    return Moment(
        asker_id=OM, person_id=RIYA_FRIEND.id, other_id=RIYA, minutes=20, way="meet",
        windows=[Window(start - timedelta(hours=1), start + timedelta(days=8))],
        options=options, expires_at=start + timedelta(days=8), state=state,
        chosen_start=start if state == "agreed" else None,
    )


def test_an_unused_time_on_offer_does_not_hold_back_next_week(context):
    today = now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=2)
    next_sunday = today + timedelta(days=7)
    first = first_request(today, [today, next_sunday])
    weekly_call(context, first)

    asyncio.run(ask_for_next_week(context))

    asked = [m for m in context.moments.rows.values() if m.id != first.id]
    assert [m.options for m in asked] == [[next_sunday]]
    assert asyncio.run(context.weekly.get(OM, RIYA_FRIEND.id)).asked_for == next_sunday


def test_not_this_week_does_not_hold_back_the_next_one(context):
    """They said none of the times suit. The ones that are left are not on offer any more."""
    today = now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=2)
    next_sunday = today + timedelta(days=7)
    first = first_request(today, [today, next_sunday], state="closed")
    weekly_call(context, first)

    asyncio.run(ask_for_next_week(context))

    asked = [m for m in context.moments.rows.values() if m.id != first.id]
    assert [m.options for m in asked] == [[next_sunday]]


def test_a_first_request_still_unanswered_waits_for_its_times(context):
    soon = now().replace(minute=0, second=0, microsecond=0) + timedelta(days=1)
    first = first_request(soon, [soon, soon + timedelta(days=7)], state="asking")
    weekly_call(context, first)

    asyncio.run(ask_for_next_week(context))

    assert list(context.moments.rows) == [first.id]
