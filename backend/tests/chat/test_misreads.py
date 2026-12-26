"""Everyday sentences the agent once got wrong. It must not change a call it wasn't asked to, and it
says so when it does only part of what was asked."""

import pytest

from .conftest import cards
from .test_remembers import agreed, calendars, tell_agent  # noqa: F401


def test_running_late_tells_them_and_leaves_the_call(om, riya, agreed, tell_agent, yes):  # noqa: F811
    words = "I'll be 10 minutes late for the call"
    message = tell_agent(om, words, about="move", call=1)
    card = message["card"]
    assert (card["kind"], card["nickname"], card["options"]) == ("plan", "Riya", [])
    assert card["words_to_send"] == words
    assert cards(riya)[-1]["kind"] == "moment"  # nothing goes out before a yes

    yes(om, message, words)
    assert cards(riya)[-1]["kind"] == "thought"
    call = next(card for card in reversed(cards(om)) if card["kind"] == "moment")
    assert (call["state"], call["chosen_start"]) == ("agreed", agreed["chosen_start"])


def test_words_meant_for_them_are_not_replaced_by_the_whole_sentence(om, agreed, tell_agent):  # noqa: F811
    filled = {"intent": "send_thought", "name_said": "Riya", "person": "Riya"}
    said = "Riya ko bolo main late hoon"
    card = tell_agent(om, said, about="move", call=1, words_to_send="main late hoon", **filled)
    assert card["card"]["words_to_send"] == "main late hoon"


def test_a_second_person_is_not_forgotten_in_silence(om, plan, say):
    said = "Riya se kal aur Dadi se Sunday ko baat karni hai"
    assert plan(om, said, "Riya")["card"]["left_out"] == "Dadi"
    # The same for someone who can only be phoned.
    card = plan(om, "Call Nana now, and Dadi", "Nana", intent="start_now")["card"]
    assert (card["kind"], card["left_out"]) == ("call", "Dadi")


def test_tapping_the_second_name_leaves_nobody_out(om, plan):
    asked = plan(om, "Talk to Rahul and Dadi", "Rahul", person_id=None)
    assert asked["card"]["kind"] == "who"
    dadi = next(p for p in asked["card"]["people"] if p["nickname"] == "Dadi")
    url = f"/v1/chat/messages/{asked['id']}/person"
    card = om.post(url, json={"person_id": dadi["person_id"]}).json()["card"]
    assert (card["nickname"], card["left_out"]) == ("Dadi", None)


def test_every_week_is_only_set_up_once_and_says_so(om, plan):
    assert plan(om, "Riya se har Sunday baat karni hai")["card"]["is_only_once"] is True
    assert plan(om, "Riya se Sunday ko baat karni hai")["card"]["is_only_once"] is False


@pytest.mark.parametrize(
    ("words", "about", "kind"),
    [
        ("Call ke liye thodi der ho jayegi", "move", "plan"),
        ("I'll be 10 minutes late for the call", "other", "plan"),
        ("कॉल में थोड़ी देर हो जाएगी", "show", "plan"),
        ("That is too late for me", "move", "move"),
        ("Can we do it later?", "move", "move"),
        ("I'm running late, reschedule it", "move", "move"),
        ("I'm late for dinner, call it off", "cancel", "cancel"),
        ("I'll be late for work", "other", "help"),
        ("When did I last talk to her?", "show", "help"),
        ("When is it?", "show", "moment"),
    ],
)
def test_what_is_and_is_not_about_the_call(om, agreed, tell_agent, words, about, kind):  # noqa: F811
    assert tell_agent(om, words, about=about, call=1)["card"]["kind"] == kind
