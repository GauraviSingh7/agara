"""Small talk, questions, several people at once, and changing a reminder or a call."""

import asyncio
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from app.features.calls import talks
from app.features.chat.inbox import tell
from app.features.chat.models import TalkedCard
from app.features.moments.models import Window

from ..conftest import DADI, OM, RIYA
from .conftest import RIYA_FRIEND, cards
from .test_agents_agree import at, respond
from .test_remembers import agreed, calendars, tap_yes, tell_agent  # noqa: F401


@pytest.fixture(autouse=True)
def nobody_talked_yet():
    talks.use_store(talks.MemoryTalks())


@pytest.fixture
def ask(say, reader):
    """Words that are answered without the AI, which is down."""

    def _ask(client, words):
        reader.problem = "timeout"
        answer = say(client, words, None).json()[1]["card"]
        reader.problem = None
        return answer

    return _ask


@pytest.mark.parametrize(
    "words, why",
    [("hi", "hello"), ("Good morning!", "hello"), ("thank you so much", "thanks"), ("bye", "bye")],
)
def test_small_talk_needs_no_ai(om, ask, words, why):
    assert ask(om, words) == {"kind": "help", "why": why}


def test_thanks_leaves_an_open_plan_open(om, plan, ask, say):
    plan(om)
    ask(om, "thanks")
    card = say(om, "no, 45 minutes", minutes=45, is_new_request=False).json()[1]["card"]
    assert (card["kind"], card["nickname"], card["minutes"]) == ("plan", "Riya", 45)


# Several people


def test_two_people_get_a_card_each(om, riya, say, reader, yes):
    async def fill_in(form, instructions, said):
        usual = {"intent": "find_moment", "day": "sunday", "part": "any", "is_new_request": True}
        if said.startswith("Dadi"):
            return usual | {"name_said": "Dadi", "person": "Dadi"}
        # The AI takes the second day for the first person.
        return usual | {"name_said": "Riya", "person": "Riya"}

    reader.fill_in = fill_in
    answers = say(om, "Talk to Riya tomorrow and Dadi on Sunday").json()[1:]
    with_riya, with_dadi = (answer["card"] for answer in answers)
    assert (with_riya["nickname"], with_dadi["nickname"]) == ("Riya", "Dadi")
    tomorrow = (datetime.now(at(with_riya["options"][0]).tzinfo) + timedelta(days=1)).date()
    assert {at(start).date() for start in with_riya["options"]} == {tomorrow}
    assert {at(start).weekday() for start in with_dadi["options"]} == {6}
    assert with_riya["left_out"] is with_dadi["left_out"] is None

    # A typed yes could be for either. Each has its own button.
    assert say(om, "yes").json()[1]["card"] == {"kind": "help", "why": "tap_each"}
    assert yes(om, answers[0], "Hi").json()["card"]["kind"] == "moment"
    assert yes(om, answers[1], "Hi").json()["card"]["nickname"] == "Dadi"


def test_one_time_for_both_and_no_shared_call(om, say):
    first, second = (
        m["card"]
        for m in say(om, "A call with Riya and Dadi together on Sunday", day="sunday").json()[1:]
    )
    assert first["options"] == second["options"]
    assert first["is_apart"] and second["is_apart"]


def test_the_same_words_go_to_each(om, riya, say):
    said = "Tell Riya, Nana and Dadi I reached home"
    sent = say(om, said, intent="send_thought", words_to_send="I reached home").json()[1:]
    assert [m["card"]["nickname"] for m in sent] == ["Riya", "Nana", "Dadi"]
    # Nana can only be phoned.
    assert [m["card"]["kind"] for m in sent] == ["plan", "call", "plan"]
    assert sent[2]["card"]["words_to_send"] == "I reached home"


# What the Board writes in the chat once someone is named on an item (see
# frontend/src/features/board/words.ts): the shape of the agent's own examples, so it goes as is.
@pytest.mark.parametrize(
    ("said", "words"),
    [
        ("Tell Dadi I dedicated Tum Hi Ho to you", "I dedicated Tum Hi Ho to you"),
        ("दादी को बताना कि मैंने Tum Hi Ho आपके नाम किया है", "मैंने Tum Hi Ho आपके नाम किया है"),
    ],
)
def test_a_dedication_goes_to_the_one_it_is_for_in_the_words_it_was_written_in(
    om, say, said, words
):
    sent = say(om, said, "Dadi", intent="send_thought", words_to_send=words).json()[1:]
    assert [m["card"]["nickname"] for m in sent] == ["Dadi"]
    assert sent[0]["card"]["words_to_send"] == words


def test_words_for_one_person_never_reach_the_other(om, say, reader):
    async def fill_in(form, instructions, said):
        usual = {"intent": "send_thought", "is_new_request": True}
        if "Riya" in said and "Dadi" not in said:
            return usual | {"name_said": "Riya", "person": "Riya", "words_to_send": "I am late"}
        words = "I reached and Riya that I am late"  # what the AI really made of it
        return usual | {"name_said": "Dadi", "person": "Dadi", "words_to_send": words}

    reader.fill_in = fill_in
    first, second = say(om, "Tell Dadi I reached and Riya that I am late").json()[1:]
    sent = [(m["card"]["nickname"], m["card"]["words_to_send"]) for m in (first, second)]
    assert sent == [("Dadi", "I reached"), ("Riya", "I am late")]


def test_no_is_about_the_plan_and_not_the_phone_card(om, say):
    answers = say(om, "Talk to Riya and Nana on Sunday", day="sunday").json()[1:]
    assert [m["card"]["kind"] for m in answers] == ["plan", "call"]
    assert say(om, "no").json()[1]["card"] == {"kind": "help", "why": "left_alone"}


def test_all_names_in_a_list_count_whoever_the_ai_takes_first(om, say):
    answers = say(om, "Dadi, Nana and Riya on Sunday", "Riya", day="sunday").json()[1:]
    assert [m["card"]["nickname"] for m in answers] == ["Riya", "Dadi", "Nana"]


def test_a_wish_for_dadi_is_never_offered_to_riya(om, say, reader):
    async def fill_in(form, instructions, said):
        usual = {"is_new_request": True, "words_to_send": "happy birthday"}
        if "Riya" not in said:
            return usual | {"intent": "send_thought", "name_said": "Dadi", "person": "Dadi"}
        # What the AI really made of it.
        return usual | {"intent": "find_moment", "name_said": "Riya", "person": "Riya"}

    reader.fill_in = fill_in
    said = "Tell Dadi happy birthday and ask Riya when she is free"
    first, second = (m["card"] for m in say(om, said).json()[1:])
    assert (first["nickname"], first["words_to_send"]) == ("Riya", None)
    assert (second["nickname"], second["words_to_send"]) == ("Dadi", "happy birthday")
    assert second["options"] == []


def test_someone_can_be_added_to_an_open_plan(om, plan, say):
    plan(om, "Tell Dadi I'm home", "Dadi", intent="send_thought", words_to_send="I'm home")
    same = dict(intent="send_thought", words_to_send="I'm home", is_new_request=False)
    first, second = say(om, "Dadi and Riya too", "Dadi", **same).json()[1:]
    assert first["card"]["nickname"] == "Dadi" and second["card"]["nickname"] == "Riya"
    # What was said for Dadi stays with Dadi. They write a line for Riya themselves.
    assert second["card"]["words_to_send"] is None


def test_a_voice_note_about_two_people_goes_to_neither(om, say, speech):
    speech.heard = "Talk to Riya and Dadi on Sunday"
    answers = say(om, voice=True, day="sunday").json()[1:]
    assert len(answers) == 2 and all(m["card"]["voice_url"] is None for m in answers)


def test_after_two_cards_a_name_says_which_one_is_meant(om, say):
    say(om, "Talk to Riya and Dadi on Sunday", day="sunday")
    change = dict(day="monday", is_new_request=False, minutes=45)
    card = say(om, "Dadi on Monday", "Dadi", **change).json()[1]["card"]
    assert (card["nickname"], card["minutes"]) == ("Dadi", 45)


def test_a_resend_shows_both_cards_again(om, reader):
    reader.filled = {"name_said": "Riya", "person": "Riya", "day": "sunday"}
    body = {"client_id": "00000000-0000-4000-8000-0000000000aa", "words": "Riya and Dadi, Sunday"}
    first, second = (om.post("/v1/chat/messages", data=body).json() for _ in range(2))
    assert len(first) == 3 and first == second
    assert len(cards(om)) == 2


# Questions


def test_what_they_said_is_their_last_message(om, riya, plan, yes, ask):
    said = dict(intent="send_thought", words_to_send="I passed!")
    yes(riya, plan(riya, "Tell Omi I passed!", "Omi", **said), "I passed!")
    yes(om, plan(om, "Tell Riya hello", intent="send_thought", words_to_send="hello"), "hello")
    card = ask(om, "What did Riya say?")
    assert (card["kind"], card["nickname"], card["is_mine"]) == ("thought", "Riya", False)
    assert ask(om, "What did Dadi say?") == {"kind": "help", "why": "no_message"}


def test_the_next_call_and_whom_to_call(om, agreed, ask):  # noqa: F811
    assert ask(om, "When is my next call?")["moment_id"] == agreed["moment_id"]
    whom = ask(om, "Who should I call today?")
    assert whom["why"] == "none_planned"
    assert [person["nickname"] for person in whom["people"]] == ["Dadi", "Nana"]


def test_no_call_yet(om, ask):
    assert ask(om, "when is my next call") == {"kind": "help", "why": "no_calls"}


# The length of a call


def test_a_longer_call_keeps_its_time_and_asks_them_again(om, riya, agreed, tell_agent, calendars):  # noqa: F811
    start = agreed["chosen_start"]
    message = tell_agent(om, "Make the call with Riya 45 minutes")
    card = message["card"]
    assert (card["kind"], card["minutes"], card["options"]) == ("move", 45, [start])
    assert cards(riya)[-1]["state"] == "agreed"

    tap_yes(om, message)
    asked = cards(riya)[-1]
    assert (asked["state"], asked["minutes"], asked["options"]) == ("asking", 45, [start])
    # It is not off, so nothing says so.
    assert asked["moved_from"] is None
    respond(riya, asked, start=start, round=asked["round"])
    for client in (om, riya):
        latest = cards(client)[-1]
        assert (latest["state"], latest["minutes"]) == ("agreed", 45)
        assert latest["chosen_start"] == start


def test_a_longer_call_moves_when_there_is_no_room(om, agreed, tell_agent, calendars):  # noqa: F811
    start = at(agreed["chosen_start"])
    calendars.busy[RIYA] = [Window(start + timedelta(minutes=30), start + timedelta(minutes=60))]
    card = tell_agent(om, "Make the call with Riya 45 minutes")["card"]
    assert card["options"] and agreed["chosen_start"] not in card["options"]


def test_a_length_in_a_new_request_is_not_about_the_old_call(om, agreed, plan):  # noqa: F811
    card = plan(om, "Set up a new 45 minute call with Riya", minutes=45)["card"]
    assert (card["kind"], card["minutes"]) == ("plan", 45)


# Reminders


@pytest.fixture
def remind(tell_agent):  # noqa: F811
    def _remind(client, what, **when):
        filled = {"intent": "remind", "remind_of": what} | when
        return tell_agent(client, f"Remind me to {what} tomorrow", **filled)["card"]

    return _remind


def test_a_reminder_is_removed_by_its_words(om, remind, ask):
    remind(om, "buy milk", day="tomorrow", at="17:00")
    kept = remind(om, "call the plumber", day="tomorrow")
    card = ask(om, "Cancel the milk reminder")
    assert (card["kind"], card["what"], card["state"]) == ("reminder", "buy milk", "cancelled")
    left = ask(om, "remove the bank reminder")
    assert [r["reminder_id"] for r in left["reminders"]] == [kept["reminder_id"]]


def test_a_reminder_moves_and_keeps_what_was_not_named(om, remind, tell_agent):  # noqa: F811
    first = remind(om, "buy milk", day="tomorrow", at="17:00")
    day = tell_agent(om, "Move the milk reminder to Monday", intent="other", day="monday")["card"]
    assert day["reminder_id"] == first["reminder_id"]
    assert (at(day["at"]).weekday(), at(day["at"]).hour) == (0, 17)
    hour = tell_agent(om, "Change the milk reminder to 6 pm", intent="other", at="18:00")["card"]
    assert (at(hour["at"]).date(), at(hour["at"]).hour) == (at(day["at"]).date(), 18)


# Spoken, and short


def speak(client, say, speech, words):
    speech.heard = words
    return say(client, voice=True).json()[1]["card"]


def test_a_spoken_yes_accepts_the_plan(om, riya, plan, say, speech):
    plan(om)
    card = speak(om, say, speech, "हाँ, भेज दो।")
    assert (card["kind"], card["state"]) == ("moment", "asking")
    assert cards(riya)[-1]["kind"] == "moment"


def test_a_spoken_no_leaves_it(om, riya, plan, say, speech):
    plan(om)
    assert speak(om, say, speech, "नहीं, रहने दो।")["why"] == "left_alone"
    assert cards(riya) == []


def test_a_yes_to_nothing_is_not_sent_to_anyone(om, plan, say, speech):
    plan(om)
    say(om, "no")
    assert speak(om, say, speech, "Yes, send it")["why"] == "nothing_open"
    assert speak(om, say, speech, "Okay")["why"] == "thanks"


def test_no_after_seeing_a_call_leaves_the_call(om, agreed, tell_agent):  # noqa: F811
    tell_agent(om, "when is it?", about="show", call=1)
    card = tell_agent(om, "नहीं, रहने दो", about="cancel", call=1)["card"]
    assert card == {"kind": "help", "why": "left_alone"}
    tell_agent(om, "when is it?", about="show", call=1)
    assert tell_agent(om, "cancel it", about="cancel", call=1)["card"]["kind"] == "cancel"


def test_yes_to_one_time_agrees(om, riya, agreed, tell_agent, say, speech):  # noqa: F811
    tap_yes(om, tell_agent(om, "Make the call with Riya 45 minutes"))
    assert speak(riya, say, speech, "हाँ जी")["state"] == "agreed"
    assert cards(om)[-1]["minutes"] == 45


def test_yes_to_several_times_waits_for_a_tap(om, riya, plan, yes, say):
    yes(om, plan(om), "Hi")
    card = say(riya, "yes").json()[1]["card"]
    assert (card["kind"], card["state"], len(card["options"])) == ("moment", "asking", 3)


def test_the_call_they_ask_for_is_there_already(om, agreed, plan):  # noqa: F811
    day = at(agreed["chosen_start"]).strftime("%A").lower()
    again = plan(om, f"Riya se {day} ko baat karni hai", day=day)["card"]
    assert (again["kind"], again["moment_id"]) == ("moment", agreed["moment_id"])
    another = plan(om, f"I want another call with Riya on {day}", day=day)["card"]
    assert another["kind"] == "plan"


def test_only_the_one_they_ask_for_every_week_is_every_week(om, say, reader):
    parts = ["Talk to Dadi tomorrow", "Riya every Sunday at 6 pm"]

    async def fill_in(form, instructions, said):
        if "person_1_part" in form["properties"]:
            roles = {f"person_{n}_role": "asked" for n in (1, 2)}
            return roles | {f"person_{n}_part": part for n, part in enumerate(parts, start=1)}
        name, day = ("Dadi", "tomorrow") if "Dadi" in said else ("Riya", "sunday")
        return {"intent": "find_moment", "name_said": name, "person": name, "day": day}

    reader.fill_in = fill_in
    answers = say(om, " and ".join(parts)).json()[1:]
    dadi, riya = (answer["card"] for answer in answers)
    assert (dadi["nickname"], dadi["repeats"], dadi["is_only_once"]) == ("Dadi", None, False)
    assert (riya["nickname"], riya["repeats"], riya["is_only_once"]) == ("Riya", "weekly", False)


@pytest.mark.parametrize(
    ("words", "answer"),
    [
        ("yes", "yes"),
        ("हाँ, बात हो गई।", "yes"),
        ("we talked", "yes"),
        ("nahi", "no"),
        ("No answer", "no"),
        ("फ़ोन नहीं उठाया", "no"),
    ],
)
def test_did_you_two_talk_can_be_answered_out_loud(om, say, speech, context, words, answer):
    ask = tell(context, OM, TalkedCard(person_id=DADI.id), uuid4(), "talked")
    asyncio.run(ask)
    card = speak(om, say, speech, words)
    assert (card["kind"], card["nickname"], card["answer"]) == ("talked", "Dadi", answer)
    # The question itself is answered too, and is not asked twice.
    assert [c["answer"] for c in cards(om)] == [answer, answer]
    last = asyncio.run(talks.store().last_talked(OM, DADI.id))
    assert (last is not None) is (answer == "yes")


def test_something_else_after_that_question_is_not_an_answer(om, plan, context):
    asyncio.run(tell(context, OM, TalkedCard(person_id=DADI.id), uuid4(), "talked"))
    assert plan(om, "Riya se baat karni hai")["card"]["kind"] == "plan"
    assert cards(om)[0]["answer"] is None


# Moving a call, from where it is


def test_a_call_moves_by_the_clock(om, agreed, tell_agent):  # noqa: F811
    start = at(agreed["chosen_start"])
    later = tell_agent(om, "can we push it by an hour?")["card"]
    assert (later["kind"], [at(o) for o in later["options"]]) == (
        "move",
        [start + timedelta(hours=1)],
    )
    say_no = tell_agent(om, "no")
    assert say_no["card"]["why"] == "left_alone"
    earlier = tell_agent(om, "make it earlier")["card"]
    options = [at(option) for option in earlier["options"]]
    assert options and all(option < start and option.date() == start.date() for option in options)


def test_the_same_time_on_another_day(om, agreed, tell_agent):  # noqa: F811
    start = at(agreed["chosen_start"])
    day = (start + timedelta(days=1)).strftime("%A").lower()
    said = dict(about="move", call=1, day=day, time_said=day)
    card = tell_agent(om, f"same time on {day}", **said)["card"]
    assert [at(option) for option in card["options"]] == [start + timedelta(days=1)]


def test_a_day_they_cannot_do_is_never_offered(om, agreed, tell_agent):  # noqa: F811
    start = at(agreed["chosen_start"])
    day = start.strftime("%A").lower()
    # What the AI really made of it: that day, and not that they are busy.
    said = dict(about="move", call=1, day=day, time_said=day, is_busy_then=False)
    card = tell_agent(om, f"I can't do {day} any more", **said)["card"]
    assert card["options"]
    assert all(at(option).date() != start.date() for option in card["options"])


def test_to_a_part_of_the_day(om, agreed, tell_agent):  # noqa: F811
    card = tell_agent(om, "can you push it to the evening?", about="move", call=1)["card"]
    assert card["options"] and all(at(option).hour >= 17 for option in card["options"])


def test_an_open_plan_moves_too(om, plan, tell_agent):  # noqa: F811
    first = plan(om, "Riya tomorrow at 5", day="tomorrow", at="17:00")["card"]
    card = tell_agent(om, "an hour later")["card"]
    assert (card["kind"], card["nickname"]) == ("plan", "Riya")
    assert at(card["options"][0]) - at(first["options"][0]) == timedelta(hours=1)


# Putting right a reminder that was just made


def test_a_reminder_just_made_can_be_put_right(om, remind, tell_agent, context):  # noqa: F811
    first = remind(om, "buy milk", day="tomorrow", at="17:00")
    fixed = tell_agent(
        om, "sorry, not tomorrow, Monday", intent="remind", remind_of="buy milk", day="monday"
    )["card"]
    assert fixed["reminder_id"] == first["reminder_id"] and len(context.reminders.rows) == 1
    assert (at(fixed["at"]).weekday(), at(fixed["at"]).hour) == (0, 17)
    later = tell_agent(om, "an hour later")["card"]
    assert at(later["at"]) - at(fixed["at"]) == timedelta(hours=1)
    assert len(context.reminders.rows) == 1


def test_a_new_reminder_never_takes_the_place_of_the_last(om, remind, context):
    first = remind(om, "buy milk", day="tomorrow", at="17:00")
    second = remind(om, "call the plumber", day="tomorrow")
    assert first["reminder_id"] != second["reminder_id"]
    assert [r.what for r in context.reminders.rows.values()] == ["buy milk", "call the plumber"]


def test_a_reminder_that_has_rung_is_made_again(om, remind, tell_agent, context):  # noqa: F811
    first = remind(om, "buy milk", day="tomorrow", at="17:00")
    [key] = context.reminders.rows
    context.reminders.rows[key] = replace(context.reminders.rows[key], state="fired")
    again = tell_agent(om, "Monday", intent="remind", remind_of="buy milk", day="monday")["card"]
    assert again["reminder_id"] != first["reminder_id"] and again["state"] == "pending"


def test_nothing_later_leaves_the_times_on_offer(om, riya, plan, yes, tell_agent):  # noqa: F811
    yes(om, plan(om, "Riya tomorrow at 9:30 pm", day="tomorrow", at="21:30"), "Hi")
    offered = cards(riya)[-1]["options"]
    card = tell_agent(riya, "make it later")["card"]
    assert (card["kind"], card["options"]) == ("move", [])
    assert cards(riya)[0]["options"] == offered and cards(om)[-1]["state"] == "asking"


@pytest.mark.parametrize("words", ["nvm", "never mind", "ok forget it", "chhodo yaar", "जाने दो"])
def test_never_mind_is_a_no(om, plan, say, words):
    plan(om)
    assert say(om, words).json()[1]["card"]["why"] == "left_alone"


# Several wishes


def test_two_wishes_are_both_answered(om, agreed, reader, say):  # noqa: F811
    parts = {"first": "Cancel the call with Riya", "second": "set up one with Dadi", "third": None}

    async def fill_in(form, instructions, said):
        if "third" in form["properties"]:
            return parts
        if "about" in form["properties"]:
            return {"about": "cancel" if "Cancel" in said.split("<new_words>")[1] else "other"}
        name = "Dadi" if "Dadi" in said else None
        intent = "find_moment" if name else "something_else"
        return {"intent": intent, "name_said": name, "person": name or "nobody"}

    reader.fill_in = fill_in
    said = "Cancel the call with Riya and set up one with Dadi"
    first, second = (m["card"] for m in say(om, said).json()[1:])
    assert (first["kind"], first["nickname"]) == ("cancel", "Riya")
    assert (second["kind"], second["nickname"]) == ("plan", "Dadi")


def test_whoever_they_have_not_talked_to_for_longest_comes_first(om, ask):
    for person_id, days in ((DADI.id, 3), (RIYA_FRIEND.id, 20)):
        long_ago = datetime.now(UTC) - timedelta(days=days)
        asyncio.run(talks.store().record(OM, person_id, long_ago))
    names = [person["nickname"] for person in ask(om, "Who should I call?")["people"]]
    assert names == ["Nana", "Riya", "Dadi"]
