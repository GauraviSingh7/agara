"""Shortly before an agreed call, it shows up again in both chats, with its Join button."""

from dataclasses import replace
from datetime import UTC, datetime, timedelta

from app.features.moments.models import Moment, Window
from app.scheduler.before_call import remind_before_calls

from ..conftest import DADI, OM, RIYA
from .conftest import RIYA_FRIEND, cards


def soon(minutes: float) -> datetime:
    return datetime.now(UTC).replace(microsecond=0) + timedelta(minutes=minutes)


def agreed_call(start: datetime, person=RIYA_FRIEND, other_id=RIYA, state="agreed") -> Moment:
    return Moment(
        asker_id=OM,
        person_id=person.id,
        other_id=other_id,
        minutes=30,
        way="meet",
        windows=[Window(start - timedelta(hours=1), start + timedelta(hours=2))],
        options=[start],
        expires_at=start + timedelta(days=1),
        state=state,
        chosen_start=start if state == "agreed" else None,
        join_url="https://meet.google.com/abc-defg-hij" if state == "agreed" else None,
    )


def moment_cards(client) -> list[dict]:
    return [card for card in cards(client) if card["kind"] == "moment"]


async def test_both_people_are_reminded_shortly_before(context, om, riya):
    call = agreed_call(soon(10))
    await context.moments.add(call)

    await remind_before_calls(context, [OM, RIYA], datetime.now(UTC))

    for client in (om, riya):
        [card] = moment_cards(client)
        assert card["moment_id"] == str(call.id)
        assert card["state"] == "agreed"
        assert card["join_url"] == "https://meet.google.com/abc-defg-hij"


async def test_nothing_while_the_call_is_still_far_off(context, om, riya):
    await context.moments.add(agreed_call(soon(40)))

    await remind_before_calls(context, [OM, RIYA], datetime.now(UTC))

    assert moment_cards(om) == moment_cards(riya) == []


async def test_nothing_once_the_call_has_started(context, om):
    await context.moments.add(agreed_call(soon(-5)))

    await remind_before_calls(context, [OM], datetime.now(UTC))

    assert moment_cards(om) == []


async def test_reminded_once_however_many_rounds(context, om, riya):
    await context.moments.add(agreed_call(soon(10)))

    for _ in range(3):
        await remind_before_calls(context, [OM, RIYA], datetime.now(UTC))

    assert len(moment_cards(om)) == len(moment_cards(riya)) == 1


async def test_a_moved_call_is_reminded_again_at_its_new_time(context, om):
    call = agreed_call(soon(10))
    await context.moments.add(call)
    await remind_before_calls(context, [OM], datetime.now(UTC))

    context.moments.rows[call.id] = replace(call, chosen_start=soon(14))
    await remind_before_calls(context, [OM], datetime.now(UTC))

    assert len(moment_cards(om)) == 2


async def test_a_cancelled_call_is_not_reminded(context, om, riya):
    await context.moments.add(agreed_call(soon(10), state="withdrawn"))

    await remind_before_calls(context, [OM, RIYA], datetime.now(UTC))

    assert moment_cards(om) == moment_cards(riya) == []


async def test_without_the_app_only_the_asker_is_reminded(context, om):
    # Dadi answered on her web page, so she has no chat to remind.
    await context.moments.add(agreed_call(soon(10), person=DADI, other_id=None))

    await remind_before_calls(context, [OM], datetime.now(UTC))

    [card] = moment_cards(om)
    assert card["nickname"] == "Dadi"


async def test_one_person_failing_does_not_stop_the_others(context, om, riya, monkeypatch):
    await context.moments.add(agreed_call(soon(10)))
    agreed = context.moments.agreed

    async def broken_for_om(user_id):
        if user_id == OM:
            raise RuntimeError("database restarting")
        return await agreed(user_id)

    monkeypatch.setattr(context.moments, "agreed", broken_for_om)
    await remind_before_calls(context, [OM, RIYA], datetime.now(UTC))

    assert moment_cards(om) == []
    assert len(moment_cards(riya)) == 1
