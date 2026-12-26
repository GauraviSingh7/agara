"""What someone tells their agent about a person is used to pick times, and theirs alone."""

from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from .conftest import cards
from .test_remembers import agreed, calendars, tell_agent  # noqa: F401

INDIA = ZoneInfo("Asia/Kolkata")


@pytest.fixture
def remember(reader, say):
    """Says something about a person, with what the AI makes of it."""

    def _remember(client, words="Riya prefers mornings", person="Riya", **filled):
        fields = {"intent": "remember", "about": "good_time", "part": "morning"} | filled
        return say(client, words, person, **fields).json()[1]

    return _remember


def hours(card) -> list[int]:
    return [datetime.fromisoformat(start).astimezone(INDIA).hour for start in card["options"]]


def test_a_favourite_time_is_kept_and_used_for_the_next_plan(om, remember, plan, say):
    assert not all(hour < 12 for hour in hours(plan(om)["card"]))
    say(om, "no")
    card = remember(om)["card"]
    assert card["memory"] == {
        "memory_id": card["memory"]["memory_id"],
        "nickname": "Riya",
        "words": "Riya prefers mornings",
    }
    assert card["is_used_for_times"] and not card["is_changed"]

    planned = plan(om)["card"]
    assert planned["options"] and all(hour < 12 for hour in hours(planned))
    assert planned["because"] == ["Riya prefers mornings"]
    # It is about Riya, and says nothing of Dadi.
    assert plan(om, "Dadi se baat", "Dadi")["card"]["because"] == []


def test_hours_they_name_now_matter_more(om, remember, plan):
    remember(om)
    card = plan(om, "Riya se shaam ko baat karni hai", part="evening")["card"]
    assert all(hour >= 17 for hour in hours(card)) and card["because"] == []


def test_hours_that_do_not_suit_are_left_out(om, remember, plan):
    words = "Riya is always busy after 5 pm"
    remember(om, words, about="bad_time", part="any", after="17:00")
    card = plan(om)["card"]
    assert card["options"] and all(hour < 17 for hour in hours(card))
    assert card["because"] == [words]


def test_a_habit_never_leaves_them_without_a_time(om, remember, plan):
    remember(om, "Riya is never free", about="bad_time", part="any", after="08:00")
    card = plan(om)["card"]
    assert card["options"] and card["because"] == []


def test_a_new_favourite_takes_the_place_of_the_old_one(om, remember, plan):
    remember(om)
    assert remember(om, "Riya prefers evenings", part="evening")["card"]["is_changed"]
    assert plan(om)["card"]["because"] == ["Riya prefers evenings"]


def test_said_about_a_plan_it_gives_that_plan_better_times(om, remember, plan):
    plan(om)
    kept = remember(om)["card"]
    better = cards(om)[-1]
    assert kept["memory"]["words"] == "Riya prefers mornings"  # they see that it is kept, too
    assert better["kind"] == "plan" and better["because"] == ["Riya prefers mornings"]
    assert all(hour < 12 for hour in hours(better))


def test_other_times_for_a_call_fit_it_too(om, remember, agreed, tell_agent):  # noqa: F811
    remember(om)
    card = tell_agent(om, "busy then", about="move", call=1)["card"]
    assert card["options"] and all(hour < 12 for hour in hours(card))


def test_only_the_one_who_said_it_can_see_or_forget_it(om, riya, remember, plan, yes, say):
    kept = remember(om)["card"]["memory"]["memory_id"]
    yes(om, plan(om), "When can we talk?")
    assert "prefers" not in str(cards(riya))
    assert riya.delete(f"/v1/memories/{kept}").status_code == 204
    asked = say(om, "What do you know about Riya?", intent="recall").json()[1]["card"]
    assert (asked["nickname"], len(asked["memories"])) == ("Riya", 1)
    theirs = say(riya, "What do you know?", None, intent="recall").json()[1]["card"]
    assert theirs["memories"] == []


def test_forgetting_is_for_good_and_in_every_card(om, remember, plan, say):
    kept = remember(om)["card"]["memory"]["memory_id"]
    plan(om)
    choose = say(om, "Forget what I said about Riya", intent="forget").json()[1]["card"]
    assert choose["to_forget"] and choose["memories"][0]["memory_id"] == kept
    for _ in range(2):
        assert om.delete(f"/v1/memories/{kept}").status_code == 204
    shown = cards(om)
    assert [c["memory"] for c in shown if c["kind"] == "memory"] == [None]
    assert "prefers mornings" not in str(shown)
    assert plan(om)["card"]["because"] == []


@pytest.mark.parametrize("person", ["Rahul", None])
def test_it_says_so_when_it_does_not_know_who(om, remember, person, say):
    said = f"{person or 'Somebody'} likes mornings"
    assert remember(om, said, person)["card"] == {"kind": "help", "why": "about_whom"}
    everything = say(om, "What do you remember?", None, intent="recall").json()[1]["card"]
    assert everything["memories"] == [] and everything["nickname"] is None


def test_a_note_is_only_kept_when_they_ask(om, remember, context):
    note = dict(about="note", part="any")
    assert remember(om, "Riya always feels unwell", **note)["card"]["kind"] != "memory"
    card = remember(om, "Remember that Riya loves chai", fact="Riya loves chai", **note)["card"]
    assert card["memory"]["words"] == "Riya loves chai" and not card["is_used_for_times"]
    # The same thing twice is one memory.
    remember(om, "Remember that Riya loves chai", fact="Riya loves chai", **note)
    assert len(context.memories.rows) == 1


def test_words_the_ai_made_up_are_never_kept(om, remember):
    assert remember(om, fact="Riya hates evenings")["card"]["memory"]["words"] == (
        "Riya prefers mornings"
    )


def test_her_means_the_person_talked_about_last(om, plan, remember, reader, say):
    plan(om, "Dadi se baat", "Dadi")
    say(om, "no")
    card = remember(om, "She prefers mornings", "Dadi")["card"]
    assert (card["memory"]["nickname"], card["memory"]["words"]) == (
        "Dadi",
        "Dadi prefers mornings",
    )


def test_someone_who_left_the_circle_is_not_shown(om, remember, circles, say):
    remember(om)
    circles[next(iter(circles))].pop(1)
    everything = say(om, "What do you remember?", None, intent="recall").json()[1]["card"]
    assert everything["memories"] == []


def test_without_a_key_nothing_is_kept(om, remember, context):
    context.memories = None
    assert remember(om)["card"]["kind"] != "memory"


def test_two_things_in_one_message_are_kept_apart(om, say, context, reader):
    async def fill_in(form, instructions, said):
        # The AI, asked about one half at a time.
        usual = {"intent": "remember", "name_said": "Riya", "person": "Riya", "fact": said}
        if "Riya" not in said:
            usual |= {"name_said": None, "person": "nobody"}
        if "Mondays" in said:
            return usual | {"about": "bad_time", "day": "monday"}
        return usual | {"about": "good_time", "part": "evening"}

    context.reader.fill_in = fill_in
    card = say(om, "Riya is always busy on Mondays and prefers evenings").json()[1]["card"]
    kept = ["Riya is always busy on Mondays", "Riya prefers evenings"]
    assert [one["words"] for one in card["memories"]] == kept
    assert [fact.kind for fact in context.memories.rows.values()] == ["bad_time", "good_time"]


@pytest.mark.parametrize(
    "words, kind",
    [
        ("Remember that Dadi's birthday is on 5 January", "memory"),
        ("Remember to buy milk for Dadi", "help"),
    ],
)
def test_remember_that_is_no_reminder(om, remember, words, kind):
    card = remember(om, words, "Dadi", about="note", part="any")["card"]
    assert card["kind"] == kind
