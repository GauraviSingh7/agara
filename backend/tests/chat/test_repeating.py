"""Reminders, birthdays and calls that come back by themselves."""

import asyncio
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest

from app.features.moments.models import Window, now
from app.features.moments.weekly import ask_for_next_week
from app.features.reminders.mine import remind_due

from ..conftest import DADI, OM, TZ
from .conftest import RIYA_FRIEND, cards
from .test_agents_agree import at, respond
from .test_remembers import calendars, tell_agent  # noqa: F401


@pytest.fixture
def remind(tell_agent):  # noqa: F811
    def _remind(client, words, what, **when):
        return tell_agent(client, words, intent="remind", remind_of=what, **when)["card"]

    return _remind


def ring(context):
    """The time of whatever is to come has come."""
    for key, row in context.reminders.rows.items():
        if row.state == "pending":
            due = now() - timedelta(seconds=1)
            context.reminders.rows[key] = replace(row, at=due)
    asyncio.run(remind_due(context))


def pending(context):
    return [r for r in context.reminders.rows.values() if r.state == "pending"]


def test_a_daily_reminder_comes_back_until_it_is_stopped(om, remind, context, tell_agent):  # noqa: F811
    card = remind(
        om, "Remind me every day at 8 am to take my medicine", "take my medicine", at="08:00"
    )
    assert card["repeats"] == "daily" and not card["is_only_once"]
    for _ in range(3):
        ring(context)
        [coming] = pending(context)
        assert timedelta() < coming.at - now() <= timedelta(days=1, minutes=1)
    # Yesterday's is not still on the list next to today's.
    states = [r.state for r in context.reminders.rows.values()]
    assert states.count("fired") == 1

    stopped = tell_agent(om, "Cancel the medicine reminder")["card"]
    assert stopped["state"] == "cancelled" and pending(context) == []
    ring(context)
    assert pending(context) == []


def test_ticking_one_off_early_keeps_the_next(om, remind, context):
    card = remind(om, "Remind me every Sunday to call Dadi", "call Dadi", day="sunday")
    first = at(card["at"])
    assert om.post(f"/v1/reminders/{card['reminder_id']}/done").status_code == 204
    [coming] = pending(context)
    assert coming.at - first == timedelta(days=7) and coming.repeats == "weekly"
    assert om.delete(f"/v1/reminders/{coming.id}").status_code == 204
    assert pending(context) == []


def test_every_day_needs_no_hour(om, remind):
    card = remind(om, "Remind me every day to drink water", "drink water")
    assert at(card["at"]).astimezone(TZ).hour == 9


def test_what_cannot_repeat_says_so(om, remind):
    card = remind(
        om, "Remind me every other day to water the plants", "water the plants", at="09:00"
    )
    assert card["repeats"] is None and card["is_only_once"]


def test_a_birthday_is_remembered_and_brought_up_every_year(om, say, context):
    said = "Remember that Dadi's birthday is on 5 January"
    note = dict(intent="remember", about="note", fact="Dadi's birthday is on 5 January")
    card = say(om, said, "Dadi", **note).json()[1]["card"]
    day = at(card["reminds_at"]).astimezone(TZ)
    assert (day.month, day.day, day.hour) == (1, 5, 9)

    ring(context)
    due = cards(om)[-1]
    assert due["is_due"] and due["what"] == "Dadi's birthday is on 5 January"
    [coming] = pending(context)
    assert coming.repeats == "yearly" and coming.at > now()

    # Forgetting it stops the reminder too.
    om.delete(f"/v1/memories/{card['memory']['memory_id']}")
    assert pending(context) == []


# Calls


@pytest.fixture
def weekly(om, plan, yes):
    """Om asks for a call every Sunday at 6."""

    def _weekly(person="Riya"):
        words = f"I want to talk to {person} every Sunday at 6 pm"
        message = plan(om, words, person, day="sunday", at="18:00")
        assert message["card"]["repeats"] == "weekly" and not message["card"]["is_only_once"]
        return yes(om, message, "Hi").json()["card"]

    return _weekly


def a_week_later(context):
    """This week's call is over, and every time it offered. Asked on a Sunday, "every Sunday"
    also offers next Sunday, so that is two weeks back."""
    latest = max(
        (end for row in context.moments.rows.values()
         for end in [row.chosen_start, *row.options] if end),
        default=now(),
    )
    weeks = 1
    while latest + timedelta(hours=4) - timedelta(days=7 * weeks) > now():
        weeks += 1
    week, ids = timedelta(days=7 * weeks), {}
    for key, row in list(context.moments.rows.items()):
        # Under another ID, as next week's then falls on the date this one had.
        ids[key] = uuid4()
        context.moments.rows[ids[key]] = replace(
            context.moments.rows.pop(key),
            id=ids[key],
            chosen_start=row.chosen_start and row.chosen_start - week,
            options=[option - week for option in row.options],
        )
    for key, row in context.weekly.rows.items():
        asked = row.asked_for and row.asked_for - week
        context.weekly.rows[key] = replace(row, asked_for=asked, moment_id=ids[row.moment_id])


def ask(context):
    asyncio.run(ask_for_next_week(context))


def test_the_other_person_is_asked_again_each_week(om, riya, weekly, context, calendars):  # noqa: F811
    first = weekly()
    theirs = cards(riya)[-1]
    assert first["is_weekly"] and theirs["is_weekly"]
    respond(riya, theirs, start=theirs["options"][0])
    ask(context)
    assert len(context.moments.rows) == 1  # this week's is still to come

    for _ in range(2):
        a_week_later(context)
        ask(context)
        ask(context)  # once is enough
        again = cards(riya)[-1]
        assert again["state"] == "asking" and len(again["options"]) == 1
        start = at(again["options"][0]).astimezone(TZ)
        assert (start.weekday(), start.hour) == (6, 18) and start > now()
        assert again["minutes"] == 20
        respond(riya, again, start=again["options"][0])
    assert len(context.moments.rows) == 3


def test_not_this_week_is_fine_and_the_next_one_still_comes(om, riya, weekly, context):
    weekly()
    declined = cards(riya)[-1]
    riya.post(f"/v1/moments/{declined['moment_id']}/decline")
    a_week_later(context)
    ask(context)
    assert cards(riya)[-1]["state"] == "asking"


@pytest.mark.parametrize("who", ["om", "riya"])
def test_either_of_the_two_can_stop_it(who, om, riya, weekly, context, tell_agent):  # noqa: F811
    first = weekly()
    client = {"om": om, "riya": riya}[who]
    if who == "om":
        assert tell_agent(om, "Stop the weekly call with Riya")["card"]["why"] == "weekly_stopped"
    else:
        assert client.delete(f"/v1/moments/{first['moment_id']}/weekly").status_code == 204
    # This week's stays.
    assert cards(riya)[-1]["state"] == "asking" and not cards(riya)[-1]["is_weekly"]
    a_week_later(context)
    ask(context)
    assert len(context.moments.rows) == 1


def test_someone_with_no_app_is_only_asked_after_a_yes(om, weekly, context, yes):
    weekly("Dadi")
    a_week_later(context)
    ask(context)
    message = om.get("/v1/chat/messages").json()[-1]
    assert message["card"]["kind"] == "plan" and message["card"]["is_again_this_week"]
    assert len(message["card"]["options"]) == 1 and len(context.moments.rows) == 1
    assert yes(om, message, "Hi").json()["card"]["kind"] == "moment"


def test_another_hour_when_that_one_is_taken(om, riya, weekly, context, calendars):  # noqa: F811
    weekly()
    # The Sunday the next request is for: this one's first time, once it is over.
    sunday = next(iter(context.moments.rows.values())).options[0]
    a_week_later(context)
    calendars.busy[OM] = [Window(sunday, sunday + timedelta(hours=1))]
    ask(context)
    options = [at(start) for start in cards(riya)[-1]["options"]]
    assert options and sunday not in options
    assert {start.astimezone(TZ).date() for start in options} == {sunday.astimezone(TZ).date()}


def test_it_ends_when_they_leave_the_circle(om, weekly, context, circles):
    weekly()
    circles[OM].remove(RIYA_FRIEND)
    a_week_later(context)
    ask(context)
    assert context.weekly.rows == {} and len(context.moments.rows) == 1
    assert DADI in circles[OM]


def test_a_daily_reminder_that_was_stopped_comes_back_once(om, remind, context):
    words = "Remind me every day at 8 am to take my medicine"
    first = remind(om, words, "take my medicine", at="08:00")
    ring(context)
    om.delete(f"/v1/reminders/{first['reminder_id']}")
    assert pending(context) == []
    # Today's and tomorrow's card are both in the chat, and both can be tapped.
    for reminder_id in list(context.reminders.rows):
        assert om.post(f"/v1/reminders/{reminder_id}/back").status_code == 204
    [coming] = pending(context)
    assert timedelta() < coming.at - now() <= timedelta(days=1, minutes=1)
