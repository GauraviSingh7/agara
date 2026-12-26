"""Dadi says in her answer when she can talk, and Om's agent turns it into times to offer."""

from dataclasses import replace
from datetime import datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from app.agent.times import WEEKDAYS
from app.features.moments.models import Window

from ..conftest import OM
from .test_agents_agree import INDIA, at, calendars, day  # noqa: F401  (calendars: fixture)
from .test_remembers import tap_yes


@pytest.fixture
def letter(om, plan, yes):
    """Om asked Dadi for a time. Returns the card and the token of her page."""
    card = yes(om, plan(om, "Dadi se baat", "Dadi"), "When can we talk?").json()["card"]
    link = om.post(f"/v1/thoughts/{card['thought_id']}/link").json()["url"]
    return card, link.split("/g/")[1]


@pytest.fixture
def says(guest, reader):
    """Dadi answers in writing, with what the AI makes of it."""

    def _says(token, words, **filled):
        reader.filled = {"is_about_talking": True, "time_said": None} | filled
        data = {"kind": "text", "client_id": str(uuid4()), "words": words, "agrees": "true"}
        return guest.post(f"/v1/guest/{token}/reply", data=data)

    return _says


def last(client) -> dict:
    return client.get("/v1/chat/messages").json()[-1]


def in_days(ahead: int) -> str:
    return WEEKDAYS[day(ahead).start.weekday()]


def days_of(card) -> set:
    return {at(o).astimezone(INDIA).date() for o in card["options"]}


def test_after_none_of_these_her_own_time_is_offered_on_the_same_page(
    om, guest, letter, says, context
):
    card, token = letter
    guest.post(f"/v1/guest/{token}/time", json={"start": None})
    name = in_days(3)
    says(token, f"{name} ko phone karna", time_said=name, day=name)

    answer, offer = (m["card"] for m in om.get("/v1/chat/messages").json()[-2:])
    assert answer["kind"] == "thought" and answer["thought"]["words"].startswith(name)
    assert (offer["kind"], offer["nickname"], offer["from_answer"]) == ("move", "Dadi", True)
    assert days_of(offer) == {day(3).start.date()}
    # Nothing is on her page before Om says yes.
    assert guest.get(f"/v1/guest/{token}").json()["moment"]["options"] == []

    done = tap_yes(om, last(om)).json()["card"]
    assert (done["state"], done["thought_id"]) == ("asking", card["thought_id"])
    shown = guest.get(f"/v1/guest/{token}").json()["moment"]
    assert shown["options"] == offer["options"] and not shown["none_suited"]
    picked = guest.post(f"/v1/guest/{token}/time", json={"start": shown["options"][0]}).json()
    assert picked["chosen_start"] == shown["options"][0]
    assert len(context.moments.rows) == 1


def test_only_times_when_om_is_free_are_offered(om, letter, says, calendars):  # noqa: F811
    _, token = letter
    noon = day(3).start + timedelta(hours=12)
    calendars.busy[OM] = [Window(day(3).start, noon)]
    says(token, f"on {in_days(3)}", time_said=in_days(3), day=in_days(3))
    options = [at(o) for o in last(om)["card"]["options"]]
    assert options and all(start >= noon for start in options)


def test_a_day_she_is_busy_is_left_out(om, letter, says):
    _, token = letter
    busy = in_days(2)
    said = dict(time_said=busy, day=busy, is_busy_then=True)
    says(token, f"{busy} nahi ho payega", **said)
    offer = last(om)["card"]
    assert offer["kind"] == "move" and day(2).start.date() not in days_of(offer)


def test_a_call_that_is_agreed_moves_only_if_it_no_longer_suits(om, guest, letter, says):
    card, token = letter
    start = card["options"][1]
    guest.post(f"/v1/guest/{token}/time", json={"start": start})
    ahead = (at(start).astimezone(INDIA).date() - day(0).start.date()).days
    same = in_days(ahead)
    says(token, f"see you on {same}", time_said=same, day=same)
    # She means the call they have, so there is nothing to offer.
    assert last(om)["card"]["kind"] == "thought"

    says(token, f"{same} is not possible", time_said=same, day=same, is_busy_then=True)
    offer = last(om)["card"]
    assert (offer["kind"], offer["start"]) == ("move", start)
    assert at(start).astimezone(INDIA).date() not in days_of(offer)
    # The agreed time stands until Om says yes.
    assert guest.get(f"/v1/guest/{token}").json()["moment"]["chosen_start"] == start


def test_a_time_in_answer_to_a_letter_without_a_question(om, plan, yes, says):
    message = plan(om, "x", "Dadi", intent="send_thought", words_to_send="I made your dal")
    card = yes(om, message, "I made your dal").json()["card"]
    link = om.post(f"/v1/thoughts/{card['thought_id']}/link").json()["url"]
    name = in_days(2)
    says(link.split("/g/")[1], f"{name} ko phone karna", time_said=name, day=name)
    offer = last(om)["card"]
    assert (offer["kind"], offer["nickname"], offer["from_answer"]) == ("plan", "Dadi", True)
    assert offer["way"] == "phone" and days_of(offer) == {day(2).start.date()}


@pytest.mark.parametrize(
    "filled",
    [
        {"is_about_talking": False, "time_said": "Sunday", "day": "sunday"},
        # The AI names a time that she never said.
        {"time_said": "Monday", "day": "monday"},
        {"time_said": None, "day": "sunday"},
    ],
)
def test_no_clear_time_only_shows_her_answer(om, letter, says, filled):
    says(letter[1], "Sunday ko kheer banayi thi", **filled)
    assert last(om)["card"]["kind"] == "thought"


def test_her_answer_arrives_also_when_the_ai_is_down(om, letter, says, reader):
    reader.problem = "daily_limit"
    says(letter[1], "Sunday ko phone karna", time_said="Sunday", day="sunday")
    assert last(om)["card"]["kind"] == "thought"


def test_deleting_her_answer_leaves_none_of_her_words(om, guest, letter, says, context):
    _, token = letter
    name = in_days(3)
    says(token, f"{name} ko doctor ke baad", time_said=name, day=name)
    guest.delete(f"/v1/guest/{token}/reply")
    kept = " ".join(row.card.model_dump_json() for row in context.chat.rows.values() if row.card)
    assert "doctor" not in kept
    assert "doctor" not in om.get("/v1/chat/messages").text


def test_dadi_abroad_means_her_own_evening(om, letter, says, circles):
    london = ZoneInfo("Europe/London")
    circles[OM][0] = replace(circles[OM][0], time_zone=london)
    name = in_days(3)
    says(letter[1], f"{name} subah", time_said=f"{name} subah", day=name, part="morning")
    hours = {datetime.fromisoformat(o).astimezone(london).hour for o in last(om)["card"]["options"]}
    assert hours and all(8 <= hour < 12 for hour in hours)
