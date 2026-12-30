"""Reminders and calendar questions have a form of their own, next to the one for talking."""

import asyncio
from datetime import datetime, time
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.agent.errands import understand_all
from app.agent.times import When
from app.agent.understand import Request
from app.voice.sarvam import SpeechError

from ..conftest import DADI

NOW = datetime(2026, 12, 26, 12, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
WAITING = Request(intent="remind", remind_of="pay rent", reminder_id=UUID(int=5))


class TwoForms:
    def __init__(self, errand: dict, talk: dict | None = None):
        self.errand, self.talk, self.messages = errand, talk or {}, {}

    async def fill_in(self, form, instructions, said):
        is_talk = "words_to_send" in form["properties"]
        self.messages["talk" if is_talk else "errand"] = said
        return self.talk if is_talk else self.errand


def read(reader, said, earlier=None):
    return asyncio.run(understand_all(reader, said, [DADI], NOW, earlier))


def test_an_errand_comes_before_a_request_to_talk():
    errand = {"intent": "remind", "remind_of": "call Dadi", "day": "tomorrow", "at": "18:00"}
    talk = {"intent": "find_moment", "name_said": "Dadi", "person": "Dadi"}
    got = read(TwoForms(errand, talk), "Remind me to call Dadi tomorrow at 6")
    assert (got.intent, got.remind_of) == ("remind", "call Dadi")
    assert got.when == When("tomorrow", at=time(18))


@pytest.mark.parametrize("intent", ["other", None, "delete_everything"])
def test_anything_else_is_a_request_to_talk(intent):
    talk = {"intent": "find_moment", "name_said": "Dadi", "person": "Dadi"}
    got = read(TwoForms({"intent": intent}, talk), "Dadi se baat karni hai")
    assert (got.intent, got.person_id) == ("find_moment", DADI.id)


def test_each_form_only_hears_of_its_own_open_request():
    reader = TwoForms({"intent": "other"}, {"intent": "something_else"})
    read(reader, "on Sunday", Request(person_id=DADI.id))
    assert reader.messages["errand"] == "on Sunday" and "so_far" in reader.messages["talk"]
    read(reader, "on Sunday", WAITING)
    assert "pay rent" in reader.messages["errand"] and reader.messages["talk"] == "on Sunday"


def test_a_time_said_later_belongs_to_the_waiting_reminder():
    errand = {"intent": "remind", "remind_of": "pay rent", "day": "tomorrow"}
    assert read(TwoForms(errand), "tomorrow", WAITING).reminder_id == WAITING.reminder_id
    errand["remind_of"] = "buy milk"
    assert read(TwoForms(errand), "remind me to buy milk", WAITING).reminder_id is None


@pytest.mark.parametrize("said", ["ਦਾਦੀ ਨੂੰ ਮਿਲਣਾ ਹੈ", "Dadi se milna hai", "I want to meet Dadi"])
def test_a_wish_to_meet_is_not_about_the_open_reminder(said):
    reader = TwoForms({"intent": "other"}, {"intent": "find_moment", "name_said": "Dadi"})
    assert read(reader, said, WAITING).intent == "find_moment"
    assert reader.messages["errand"] == said


def test_a_reminder_to_meet_still_is():
    reader = TwoForms({"intent": "remind", "remind_of": "pay rent", "day": "tomorrow"})
    read(reader, "remind me tomorrow, before I go to meet Dadi", WAITING)
    assert "pay rent" in reader.messages["errand"]


@pytest.mark.parametrize(("minutes", "kept"), [(10, 10), (0, None), ("10", None), (10**6, None)])
def test_only_sensible_minutes_are_kept(minutes, kept):
    errand = {"intent": "remind", "remind_of": "x", "in_minutes": minutes}
    assert read(TwoForms(errand), "x").in_minutes == kept


def test_an_ai_that_is_down_is_noticed():
    class Down:
        async def fill_in(self, *_):
            raise SpeechError("unreachable")

    with pytest.raises(SpeechError):
        read(Down(), "hello")


def test_numbers_in_the_reminder_itself_are_no_hours():
    errand = {"intent": "remind", "remind_of": "buy 5 to 6 chairs", "day": "sunday"}
    assert read(TwoForms(errand), "Remind me on Sunday to buy 5 to 6 chairs").when == When("sunday")


def test_a_reminder_for_every_week_is_known_to_repeat():
    errand = {"intent": "remind", "remind_of": "call Dadi", "day": "sunday"}
    assert read(TwoForms(errand), "Remind me every Sunday to call Dadi").repeats == "weekly"
    assert read(TwoForms(errand), "Remind me on Sunday to call Dadi").repeats is None
    every_other = read(TwoForms(errand), "Remind me every other Sunday to call Dadi")
    assert every_other.repeats is None and every_other.is_only_once


@pytest.mark.parametrize(
    ("said", "what", "at"),
    [
        ("Every weekday at 7 remind me to walk", "walk", time(19)),
        ("Remind me at 7 am to walk", "walk", time(7)),
        ("कल 9 बजे दूध लाने की याद दिलाना", "दूध लाने", time(9)),
        ("Remind me to buy a ticket for the show at 8", "buy a ticket for the show at 8", None),
    ],
)
def test_an_hour_the_ai_skipped(said, what, at):
    errand = {"intent": "remind", "remind_of": what, "day": "tomorrow"}
    assert read(TwoForms(errand), said).when.at == at


def test_an_hour_next_to_a_part_of_the_day():
    errand = {"intent": "other", "day": "tomorrow", "part": "morning"}
    request = read(TwoForms(errand), "kal subah 7 baje utha dena")
    assert (request.intent, request.when.at, request.when.part) == ("remind", time(7), "any")


def test_note_this_down_is_a_reminder_whatever_the_ai_says():
    talk = {"intent": "send_thought", "name_said": "Dadi", "person": "Dadi"}
    got = read(TwoForms({"intent": "other"}, talk), "Note kar lo, Dadi ko photos bhejni hai")
    assert (got.intent, got.remind_of) == ("remind", "Dadi ko photos bhejni hai")
