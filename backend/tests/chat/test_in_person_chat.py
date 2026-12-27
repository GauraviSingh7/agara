"""Meeting in person, through the chat: the plan, the yes, and what each of the two is shown."""

from datetime import datetime, time, timedelta
from uuid import UUID

import pytest

from app.features.chat.models import ChatMessage, PlanCard
from app.features.moments.models import Window, now

from ..conftest import OM, RIYA, TZ
from .conftest import cards

MEETING = "Meet Riya at Blue Tokai on Saturday"
BLUE_TOKAI = {
    "kind": "named",
    "words": "Blue Tokai",
    "map_url": "https://www.google.com/maps/search/?api=1&query=Blue+Tokai",
}
OPEN = {"kind": "open", "words": None, "map_url": None}


@pytest.fixture
def meet(plan):
    """The agent's answer to a wish to meet. The keywords are what the AI makes of it."""

    def _meet(client, words=MEETING, **filled):
        filled = {"day": "saturday", "where": "named", "place_said": "Blue Tokai"} | filled
        return plan(client, words, **filled)

    return _meet


@pytest.fixture
def agreed(om, riya, meet, yes):
    """Om asked, and Riya tapped a time. Returns Om's card and hers."""

    def _agreed(words=MEETING, **filled):
        card = yes(om, meet(om, words, **filled), "See you?").json()["card"]
        answer = {"start": card["options"][0]}
        url = f"/v1/moments/{card['moment_id']}/answer"
        assert riya.post(url, json=answer).status_code == 204
        return cards(om)[-1], cards(riya)[-1]

    return _agreed


def hours(card: dict) -> list[time]:
    return [datetime.fromisoformat(start).astimezone(TZ).time() for start in card["options"]]


def test_the_plan_has_the_place_and_nothing_is_sent(om, riya, meet):
    card = meet(om)["card"]
    assert (card["kind"], card["way"], card["place"]) == ("plan", "in_person", BLUE_TOKAI)
    assert card["minutes"] == 90 and card["options"]
    assert "is_in_person" not in card and cards(riya) == []


def test_a_request_for_a_call_has_no_place(om, plan):
    card = plan(om, "Set up a Google Meet with Riya")["card"]
    assert (card["way"], card["place"], card["minutes"]) == ("meet", None, 20)


def test_both_see_it_as_a_meeting_and_no_link(agreed):
    for card in agreed():
        assert (card["state"], card["way"], card["place"]) == ("agreed", "in_person", BLUE_TOKAI)
        assert card["join_url"] is None and card["minutes"] == 90


def test_a_link_cannot_be_pasted_on_a_meeting(om, agreed):
    mine, _ = agreed()
    url = f"/v1/moments/{mine['moment_id']}/meet-link"
    answer = om.put(url, json={"url": "https://meet.google.com/abc-defg-hij"})
    assert answer.status_code == 422 and "in person" in answer.json()["detail"]


def test_her_agent_never_agrees_alone_even_when_allowed(om, riya, meet, yes, context):
    context.allowed.rows.add((RIYA, OM))
    mine = yes(om, meet(om), "See you?").json()["card"]
    [hers] = [card for card in cards(riya) if card["kind"] == "moment"]
    assert (mine["state"], hers["state"]) == ("asking", "asking")
    assert hers["agent_may_agree"] is False
    assert riya.put(f"/v1/moments/{mine['moment_id']}/allow").status_code == 204
    assert cards(riya)[-1]["state"] == "asking"


def test_my_house_is_oms_home_to_her(om, riya, meet, yes):
    message = meet(om, "Lunch with Riya at my house on Sunday", day="sunday", place_said=None)
    assert message["card"]["place"] == {"kind": "my_home", "words": None, "map_url": None}
    yes(om, message, "Come over")
    assert cards(riya)[-1]["place"] == {"kind": "their_home", "words": None, "map_url": None}


@pytest.mark.parametrize(
    "words, first, last",
    [
        ("Lunch with Riya on Saturday", time(12, 30), time(13, 30)),
        ("Breakfast with Riya on Saturday", time(8), time(8, 30)),
        ("Dinner with Riya on Saturday", time(19), time(20, 30)),
        ("Coffee with Riya on Saturday", time(10), time(17, 30)),
    ],
)
def test_a_meal_is_offered_at_its_own_hours(om, meet, words, first, last):
    card = meet(om, words, place_said=None)["card"]
    assert card["place"] == OPEN and hours(card)
    assert all(first <= start <= last for start in hours(card))


def test_dinner_at_nine_is_offered_and_is_shorter(om, meet):
    words = "Dinner at 9 pm with Riya on Saturday"
    card = meet(om, words, at="21:00", place_said=None)["card"]
    assert card["minutes"] == 60 and hours(card)[0] == time(21)


def test_lunch_moved_to_another_day_is_still_lunch(om, riya, agreed, say):
    mine, _ = agreed("Lunch with Riya on Saturday", place_said=None)
    reply = say(om, "Move the lunch with Riya to Sunday", about="move", call=1,
                time_said="Sunday", day="sunday")  # fmt: skip
    card = reply.json()[1]["card"]
    assert (card["kind"], card["way"]) == ("move", "in_person")
    assert card["options"] and all(time(12, 30) <= start <= time(13, 30) for start in hours(card))


def test_moving_it_keeps_the_place(om, riya, agreed, say, yes):
    mine, _ = agreed()
    reply = say(om, "Move the meeting with Riya to Sunday", about="move", call=1,
                time_said="Sunday", day="sunday")  # fmt: skip
    message = reply.json()[1]
    assert (message["card"]["kind"], message["card"]["place"]) == ("move", BLUE_TOKAI)
    assert yes(om, message).json()["card"]["place"] == BLUE_TOKAI
    assert cards(riya)[-1]["place"] == BLUE_TOKAI


def test_cancelling_shows_what_is_cancelled(om, agreed, say):
    agreed()
    reply = say(om, "Cancel the meeting with Riya", about="cancel", call=1)
    card = reply.json()[1]["card"]
    assert (card["kind"], card["way"], card["place"]) == ("cancel", "in_person", BLUE_TOKAI)


def test_every_sunday_plans_only_the_next_one_and_nothing_fails(om, riya, meet, yes, context):
    words = "Meet Riya at Blue Tokai every Sunday"
    message = meet(om, words, day="sunday")
    card = message["card"]
    assert card["is_only_once"] and card["repeats"] is None and cards(riya) == []
    assert yes(om, message, "Sundays?").status_code == 200
    assert context.weekly.rows == {}


def test_someone_who_can_only_be_rung_is_rung_to_agree(om, meet, context):
    card = meet(om, "I want to meet Nana", person="Nana", place_said=None, day="any")["card"]
    assert (card["kind"], card["way"], card["place"]) == ("call", "in_person", OPEN)
    assert card["best_time"] is None and card["reminder_id"] is None
    assert context.reminders.rows == {}


def test_an_agreed_call_does_not_swallow_a_wish_to_meet_nor_the_other_way(
    om, riya, plan, yes, meet, context
):
    card = yes(om, plan(om, day="saturday"), "Call?").json()["card"]
    riya.post(f"/v1/moments/{card['moment_id']}/answer", json={"start": card["options"][0]})
    # The follow-up form could take these words for a move of that call.
    lunch = meet(om, "I want to meet Riya at Blue Tokai on Saturday", about="move", call=1)
    assert (lunch["card"]["kind"], lunch["card"]["way"]) == ("plan", "in_person")
    done = yes(om, lunch, "Lunch?").json()["card"]
    riya.post(f"/v1/moments/{done['moment_id']}/answer", json={"start": done["options"][0]})
    again = plan(om, "Riya se meet on Saturday", day="saturday", about="other")["card"]
    assert (again["kind"], again["way"]) == ("moment", "in_person")
    call = plan(om, "Talk to Riya on Saturday", day="saturday", about="other")["card"]
    assert (call["kind"], call["way"]) == ("moment", "meet")


def test_travel_is_kept_free_on_both_sides(om, meet, context):
    """A meeting is not offered 10 minutes after another call."""

    class BusyUntilSix:
        async def free(self, user_id, windows):
            saturday = windows[0].start.astimezone(TZ).date()
            busy = datetime.combine(saturday, time(18), TZ)
            return [Window(max(w.start, busy), w.end) for w in windows if w.end > busy]

    context.calendars = BusyUntilSix()
    card = meet(om, "Meet Riya on Saturday at 6 to 8 pm", after="18:00", before="20:00")["card"]
    assert hours(card) == [time(18, 30)]


def test_a_meeting_is_at_least_two_hours_away(om, meet):
    card = meet(om, "I want to meet Riya today", day="today", place_said=None)["card"]
    soonest = now() + timedelta(hours=1, minutes=59)
    assert all(datetime.fromisoformat(start) > soonest for start in card.get("options", []))


def test_it_is_kept_until_they_tap_a_name(om, meet):
    message = meet(om, "Meet Rahul at Blue Tokai", person=None, name_said="Rahul")
    assert message["card"]["kind"] == "who"
    riya_id = next(p["person_id"] for p in message["card"]["people"] if p["nickname"] == "Riya")
    url = f"/v1/chat/messages/{message['id']}/person"
    card = om.post(url, json={"person_id": riya_id}).json()["card"]
    assert (card["way"], card["place"]) == ("in_person", BLUE_TOKAI)


def test_it_lasts_while_they_fill_in_the_rest(om, plan, meet):
    meet(om)
    card = plan(om, "No, Sunday", day="sunday", is_new_request=False)["card"]
    assert (card["way"], card["place"]) == ("in_person", BLUE_TOKAI)
    card = plan(om, "ok, a call then", is_new_request=False)["card"]
    assert (card["way"], card["place"]) == ("meet", None)


def test_when_no_time_is_free(om, meet, context):
    class Busy:
        async def free(self, user_id, windows):
            return []

    context.calendars = Busy()
    card = meet(om)["card"]
    assert (card["kind"], card["way"]) == ("no_times", "in_person")


def test_without_the_ai_the_place_is_left_open(om, plan, reader):
    reader.problem = "unreachable"
    message = plan(om, MEETING)
    riya_id = next(p["person_id"] for p in message["card"]["people"] if p["nickname"] == "Riya")
    url = f"/v1/chat/messages/{message['id']}/person"
    card = om.post(url, json={"person_id": riya_id}).json()["card"]
    assert (card["way"], card["place"]) == ("in_person", OPEN)


@pytest.mark.parametrize(
    "typed, mine, hers",
    [
        (None, "Blue Tokai", "Blue Tokai"),
        ("  Third   Wave ", "Third Wave", "Third Wave"),
        ("", "open", "open"),
        ("my house", "my_home", "their_home"),
        ("Riya's place", "their_home", "my_home"),
    ],
)
def test_the_place_they_type_on_the_card_is_the_one_sent(om, riya, meet, typed, mine, hers):
    url = f"/v1/chat/messages/{meet(om)['id']}/yes"
    answer = om.post(url, json={"words": "See you?", "place": typed}).json()["card"]
    for card, expected in ((answer, mine), (cards(riya)[-1], hers)):
        assert (card["place"]["words"] or card["place"]["kind"]) == expected


def test_a_place_that_is_too_long_is_refused_and_nothing_is_sent(om, riya, meet):
    url = f"/v1/chat/messages/{meet(om)['id']}/yes"
    answer = om.post(url, json={"words": "See you?", "place": "x" * 61})
    assert answer.status_code == 422 and "60" in answer.json()["detail"]
    assert cards(riya) == []


def test_make_it_a_call_instead_plans_again_and_sends_nothing(om, riya, meet, yes):
    message = meet(om, repeats=None)
    url = f"/v1/chat/messages/{message['id']}/yes"
    card = om.post(url, json={"words": "x", "as_call": True}).json()["card"]
    assert (card["kind"], card["way"], card["place"]) == ("plan", "meet", None)
    assert card["minutes"] == 20 and card["options"] and cards(riya) == []
    assert cards(om)[-1] == card
    assert yes(om, message, "Call?").json()["card"]["way"] == "meet"


def test_a_typed_yes_sends_the_line_about_meeting(om, riya, meet, say, context):
    meet(om)
    say(om, "yes", None)
    [thought] = context.thoughts.rows.values()
    assert thought.words == "When can we meet? Pick a time that suits you."


def test_the_other_persons_place_never_reaches_the_ai(om, riya, meet, yes, say, reader):
    yes(om, meet(om), "See you?")
    seen: list[str] = []
    fill = reader.fill_in

    async def recording(form, instructions, said):
        seen.append(instructions + said)
        return await fill(form, instructions, said)

    reader.fill_in = recording
    say(riya, "I can't make it then", "Omi", about="move", call=1)
    assert any("to meet in person" in text for text in seen)
    assert not any("Blue Tokai" in text for text in seen)


def test_a_card_saved_before_meetings_still_loads_as_a_call(om, plan, yes, context):
    message = plan(om, day="saturday")
    key = UUID(message["id"])
    saved = context.chat.rows[key].card.model_dump(mode="json")
    saved["request"]["is_in_person"] = True
    old = ChatMessage(id=key, owner_id=OM, author="agent", card=PlanCard.model_validate(saved))
    context.chat.rows[key] = old
    assert cards(om)[-1]["way"] == "meet"
    assert yes(om, message, "Hi").json()["card"]["way"] == "meet"


def test_nothing_is_said_of_a_second_person_who_is_only_in_the_place(om, meet, say):
    words = "Meet Riya at Dadi's Kitchen on Saturday"
    reply = meet(om, words, place_said="Dadi's Kitchen")
    assert reply["card"]["place"]["words"] == "Dadi's Kitchen"
    assert reply["card"]["left_out"] is None and len(cards(om)) == 1


def test_kal_milte_hain_is_a_goodbye(om, say, context):
    card = say(om, "Kal milte hain", None).json()[1]["card"]
    assert card == {"kind": "help", "why": "bye"} and context.moments.rows == {}


def test_making_it_longer_keeps_its_time_and_place(om, riya, agreed, say, yes):
    mine, _ = agreed("Lunch with Riya at Blue Tokai on Saturday")
    message = say(om, "Make it 2 hours", None).json()[1]
    card = message["card"]
    assert (card["kind"], card["minutes"], card["place"]) == ("move", 120, BLUE_TOKAI)
    assert card["options"] == [mine["chosen_start"]]
    done = yes(om, message).json()["card"]
    assert (done["minutes"], done["way"], done["place"]) == (120, "in_person", BLUE_TOKAI)


def test_her_page_still_opens_for_a_meeting(om, guest, meet, yes):
    """It does not say yet that it is a meeting, but choosing a time works."""
    message = meet(om, "Meet Dadi at Blue Tokai on Saturday", person="Dadi")
    card = yes(om, message, "See you?").json()["card"]
    link = om.post(f"/v1/thoughts/{card['thought_id']}/link").json()["url"]
    token = link.rsplit("/", 1)[1]
    shown = guest.get(f"/v1/guest/{token}").json()["moment"]
    assert shown["minutes"] == 90 and shown["options"]
    answer = guest.post(f"/v1/guest/{token}/time", json={"start": shown["options"][0]})
    assert answer.status_code == 200 and answer.json()["join_url"] is None
