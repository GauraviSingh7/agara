"""Once an agreed call is over, both people are asked "Did you two talk?"."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import pytest

from app.features.moments.models import Moment, Window
from app.scheduler import after_call
from app.scheduler.after_call import ask_after_calls, keep_asking_after_calls

from ..conftest import DADI, OM, RIYA
from .conftest import OM_FRIEND, RIYA_FRIEND, cards


def ago(minutes: float) -> datetime:
    return datetime.now(UTC).replace(microsecond=0) - timedelta(minutes=minutes)


def call(start: datetime, minutes=20, person=RIYA_FRIEND, other_id=RIYA, state="agreed") -> Moment:
    return Moment(
        asker_id=OM, person_id=person.id, other_id=other_id, minutes=minutes, way="meet",
        windows=[Window(start - timedelta(hours=1), start + timedelta(hours=2))],
        options=[start], expires_at=start + timedelta(days=1), state=state,
        chosen_start=start if state == "agreed" else None,
    )


def talked(client) -> list[dict]:
    return [card for card in cards(client) if card["kind"] == "talked"]


async def test_both_are_asked_about_each_other_once_it_is_over(context, om, riya):
    await context.moments.add(call(ago(25)))  # 20 minutes long, over 5 minutes ago

    await ask_after_calls(context, [OM, RIYA], datetime.now(UTC))

    [for_om], [for_riya] = talked(om), talked(riya)
    assert (for_om["nickname"], for_om["person_id"]) == ("Riya", str(RIYA_FRIEND.id))
    assert (for_riya["nickname"], for_riya["person_id"]) == ("Omi", str(OM_FRIEND.id))


async def test_not_while_the_call_may_still_be_going(context, om):
    await context.moments.add(call(ago(10)))  # 20 minutes long

    await ask_after_calls(context, [OM], datetime.now(UTC))

    assert talked(om) == []


async def test_not_before_it_has_started(context, om):
    await context.moments.add(call(ago(-30)))

    await ask_after_calls(context, [OM], datetime.now(UTC))

    assert talked(om) == []


async def test_asked_once_however_many_rounds(context, om):
    await context.moments.add(call(ago(25)))

    for _ in range(3):
        await ask_after_calls(context, [OM], datetime.now(UTC))

    assert len(talked(om)) == 1


async def test_a_call_moved_and_held_again_is_asked_about_again(context, om):
    first = call(ago(90))
    await context.moments.add(first)
    await ask_after_calls(context, [OM], datetime.now(UTC))

    context.moments.rows[first.id] = replace(first, chosen_start=ago(25))
    await ask_after_calls(context, [OM], datetime.now(UTC))

    assert len(talked(om)) == 2


async def test_a_cancelled_call_is_not_asked_about(context, om):
    await context.moments.add(call(ago(25), state="withdrawn"))

    await ask_after_calls(context, [OM], datetime.now(UTC))

    assert talked(om) == []


async def test_without_the_app_only_the_asker_is_asked(context, om):
    await context.moments.add(call(ago(25), person=DADI, other_id=None))

    await ask_after_calls(context, [OM], datetime.now(UTC))

    [card] = talked(om)
    assert card["nickname"] == "Dadi"


async def test_one_person_failing_does_not_stop_the_others(context, om, riya, monkeypatch):
    await context.moments.add(call(ago(25)))
    agreed = context.moments.agreed

    async def broken_for_om(user_id):
        if user_id == OM:
            raise RuntimeError("database restarting")
        return await agreed(user_id)

    monkeypatch.setattr(context.moments, "agreed", broken_for_om)
    await ask_after_calls(context, [OM, RIYA], datetime.now(UTC))

    assert talked(om) == []
    assert len(talked(riya)) == 1


async def test_the_loop_asks_everyone_who_is_set_up_each_round(context, om, monkeypatch):
    """Like the other loops, it asks for everyone again each round, for people new since."""
    await context.moments.add(call(ago(25)))

    async def everyone():
        return [OM]

    async def stop(_seconds):
        raise asyncio.CancelledError

    monkeypatch.setattr(after_call.asyncio, "sleep", stop)
    with pytest.raises(asyncio.CancelledError):
        await keep_asking_after_calls(context, everyone)

    assert len(talked(om)) == 1
