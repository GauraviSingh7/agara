"""Agara only plans calls, and the card says so when someone asked to meet."""

from .conftest import cards

MEETING = "Let's meet Riya at a cafe on Saturday"


def test_the_plan_says_it_is_only_a_call_and_nothing_is_sent(om, riya, plan):
    card = plan(om, MEETING, day="saturday")["card"]
    assert card["kind"] == "plan" and card["is_in_person"] and card["options"]
    assert cards(riya) == []


def test_a_request_for_a_call_says_nothing_of_the_sort(om, plan):
    assert not plan(om, "Set up a Google Meet with Riya")["card"]["is_in_person"]


def test_it_is_kept_until_they_tap_a_name(om, plan):
    message = plan(om, "Let's meet Rahul at a cafe", person=None, name_said="Rahul")
    assert message["card"]["kind"] == "who"
    riya_id = next(p["person_id"] for p in message["card"]["people"] if p["nickname"] == "Riya")
    url = f"/v1/chat/messages/{message['id']}/person"
    assert om.post(url, json={"person_id": riya_id}).json()["card"]["is_in_person"]


def test_it_lasts_while_they_fill_in_the_rest(om, plan):
    plan(om, "I want to meet Riya")
    card = plan(om, "Sunday", day="sunday", is_new_request=False)["card"]
    assert card["is_in_person"]
    card = plan(om, "ok, a call then", is_new_request=False)["card"]
    assert not card["is_in_person"]


def test_someone_who_can_only_be_rung(om, plan):
    card = plan(om, "I want to meet Nana", person="Nana")["card"]
    assert card["kind"] == "call" and card["is_in_person"]


def test_when_no_time_is_free(om, plan, context):
    class Busy:
        async def free(self, user_id, windows):
            return []

    context.calendars = Busy()
    card = plan(om, MEETING, day="saturday")["card"]
    assert card["kind"] == "no_times" and card["is_in_person"]


def test_without_the_ai_the_wish_is_still_noted(om, plan, reader):
    reader.problem = "unreachable"
    message = plan(om, MEETING)
    riya_id = next(p["person_id"] for p in message["card"]["people"] if p["nickname"] == "Riya")
    url = f"/v1/chat/messages/{message['id']}/person"
    assert om.post(url, json={"person_id": riya_id}).json()["card"]["is_in_person"]
