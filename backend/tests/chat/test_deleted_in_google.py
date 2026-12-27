"""Someone deletes an agreed call in Google Calendar, and their agent asks what they would like."""

import asyncio

import pytest

from app.scheduler.deleted_calls import ask_about_deleted_calls

from ..conftest import OM, RIYA
from .conftest import cards
from .test_agents_agree import respond
from .test_remembers import Google, tap_yes, tell_agent  # noqa: F401


class Calendar(Google):
    def __init__(self):
        super().__init__()
        self.deleted, self.kept, self.looked = {}, [], None

    async def dropped(self, moment):
        if self.looked:
            await self.looked(moment)
        return dict(self.deleted)

    async def put_back(self, user_id, moment):
        self.kept.append(user_id)
        self.deleted.pop(user_id, None)


@pytest.fixture
def calendars(context):
    context.calendars = Calendar()
    return context.calendars


@pytest.fixture
def agreed(om, riya, plan, yes, calendars):
    card = yes(om, plan(om), "When can we talk?").json()["card"]
    respond(riya, card, start=card["options"][0])
    return cards(om)[-1]


@pytest.fixture
def look(context):
    return lambda: asyncio.run(ask_about_deleted_calls(context))


def last(client) -> dict:
    return client.get("/v1/chat/messages").json()[-1]


def choose(client, message, choice):
    return client.post(f"/v1/chat/messages/{message['id']}/dropped", json={"choice": choice})


def test_only_the_one_who_deleted_it_is_asked_and_only_once(om, riya, agreed, calendars, look):
    look()
    assert last(riya)["card"]["kind"] == "moment"
    calendars.deleted = {RIYA: "1"}
    look()
    look()
    asked = [card for card in cards(riya) if card["kind"] == "dropped"]
    assert asked == [
        {
            "kind": "dropped",
            "nickname": "Omi",
            "has_app": True,
            "start": agreed["chosen_start"],
            "way": "meet",
            "place": None,
        }
    ]
    # Om hears nothing yet, and the call stands.
    assert last(om)["card"]["state"] == "agreed"


def test_cancelling_tells_both(om, riya, agreed, calendars, look):
    calendars.deleted = {RIYA: "1"}
    look()
    assert choose(riya, last(riya), "cancel").json()["card"]["state"] == "cancelled"
    assert last(om)["card"]["state"] == "cancelled" and len(calendars.cancelled) == 1


def test_another_time_is_shown_before_anything_changes(om, riya, agreed, calendars, look):
    calendars.deleted = {OM: "1"}
    look()
    message = last(om)
    card = choose(om, message, "move").json()["card"]
    assert card["kind"] == "move" and agreed["chosen_start"] not in card["options"]
    assert last(riya)["card"]["state"] == "agreed"
    tap_yes(om, message)
    assert last(riya)["card"]["state"] == "asking"
    assert last(riya)["card"]["moved_from"] == agreed["chosen_start"]


def test_keeping_it_puts_it_back_and_a_new_deletion_is_noticed(om, riya, agreed, calendars, look):
    calendars.deleted = {RIYA: "1"}
    look()
    message = last(riya)
    assert choose(riya, message, "keep").json()["card"]["state"] == "agreed"
    choose(riya, message, "cancel")  # a second tap, from an old screen
    assert calendars.kept == [RIYA] and last(om)["card"]["state"] == "agreed"
    calendars.deleted = {RIYA: "2"}
    look()
    assert last(riya)["card"]["kind"] == "dropped"


def test_a_call_that_was_cancelled_or_moved_meanwhile_is_not_asked_about(
    om, riya, agreed, calendars, context, look
):
    calendars.deleted = {RIYA: "1"}

    async def cancel_meanwhile(moment):
        await context.moments.withdraw(moment.id)

    calendars.looked = cancel_meanwhile
    look()
    assert not [card for card in cards(riya) if card["kind"] == "dropped"]


def test_an_old_question_shows_how_the_call_stands_now(om, riya, agreed, calendars, context, look):
    calendars.deleted = {RIYA: "1"}
    look()
    message = last(riya)
    asyncio.run(context.moments.withdraw(next(iter(context.moments.rows))))
    shown = riya.get(f"/v1/chat/messages/{message['id']}").json()["card"]
    assert (shown["kind"], shown["state"]) == ("moment", "cancelled")
    assert choose(riya, message, "keep").json()["card"]["state"] == "cancelled"
    assert calendars.kept == []


def test_a_calendar_that_is_down_does_not_stop_the_others(om, riya, agreed, calendars, look):
    async def down(moment):
        raise TimeoutError

    calendars.looked = down
    look()
    calendars.looked, calendars.deleted = None, {RIYA: "1"}
    look()
    assert last(riya)["card"]["kind"] == "dropped"


def test_nobody_else_can_choose(om, riya, agreed, calendars, look):
    calendars.deleted = {RIYA: "1"}
    look()
    assert choose(om, last(riya), "cancel").status_code == 404
    assert choose(riya, last(riya), "explode").status_code == 422


def test_it_can_be_answered_in_words(om, riya, agreed, calendars, look, tell_agent, reader):  # noqa: F811
    calendars.deleted = {RIYA: "1"}
    look()
    card = tell_agent(riya, "find another time", about="move", call=1)["card"]
    assert (card["kind"], card["nickname"]) == ("move", "Omi")
