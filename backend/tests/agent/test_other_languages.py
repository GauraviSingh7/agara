"""Gujarati, Kannada, Malayalam, Odia, Tamil and Telugu, read by the rules written for Hindi.

One list of sentences for all of them, in said_in_each_language.json. Bengali, Marathi and Punjabi
have files of their own.
"""

import json
import re
from datetime import date, time, timedelta
from pathlib import Path
from uuid import UUID

import pytest

from app.agent import everyday, gujarati, kannada, malayalam, odia, replies, tamil, telugu
from app.agent.errands import asks_to_be_reminded
from app.agent.hear_fact import looks_like_a_fact
from app.agent.in_person import asks_for_call, asks_to_meet
from app.agent.names import names_in
from app.agent.outings import home_in
from app.agent.plain_words import (
    days_in,
    days_ruled_out,
    hour_said,
    hour_said_after,
    hours_between,
    part_said,
    says_no_today,
)
from app.agent.relatives import are_different
from app.agent.repeats import birthday_in, repeats_said, without_when
from app.agent.shifts import Shift, shift_said
from app.agent.their_words import only_their_words
from app.agent.twins import in_hindi
from app.voice.context import Person

TABLES = {"gu": gujarati, "kn": kannada, "ml": malayalam, "od": odia, "ta": tamil, "te": telugu}
SAID = json.loads(Path(__file__).with_name("said_in_each_language.json").read_text("utf-8"))
TODAY = date(2026, 12, 25)
RIYA = Person(UUID(int=1), "Riya", "en-IN")


@pytest.fixture(params=SAID)
def said(request):
    return SAID[request.param]


@pytest.mark.parametrize("table", TABLES.values(), ids=TABLES)
def test_no_word_is_listed_twice(table):
    words = [word for spellings in table.TWINS for word in spellings.split("|")]
    assert len(words) == len(set(words))


@pytest.mark.parametrize("table", TABLES.values(), ids=TABLES)
def test_every_language_knows_the_same_things(table):
    assert set(table.TWINS.values()) >= set(tamil.TWINS.values())


def test_yes_and_no(said):
    for one in said["yes"]:
        assert replies.is_yes(one) and not replies.is_no(one), one
    for one in said["no"]:
        assert replies.is_no(one) and not replies.is_yes(one), one


def test_small_talk(said):
    for kind in ("hello", "thanks", "bye"):
        assert everyday.small_talk(said[kind]) == kind, said[kind]
    assert everyday.small_talk(said["talk"]) is None


def test_did_you_talk(said):
    assert replies.says_they_talked(said["talked"]) is True
    assert replies.says_they_talked(said["not_talked"]) is False


def test_a_time_to_talk(said):
    talk = said["talk"]
    assert days_in(talk) == ["tomorrow"] and part_said(talk) == "evening"
    assert hour_said(talk, "evening") == time(18)
    assert asks_for_call(talk) and not asks_to_meet(talk)
    assert list(names_in(talk, [RIYA]).values()) == [RIYA]
    assert days_in(said["after"]) == ["sunday"]
    assert hour_said_after(said["after"], "any") == time(19)
    assert hours_between(said["between"], "any") == (time(16), time(18))
    assert days_ruled_out(said["not_sunday"]) == ("sunday",)


def test_today_is_only_there_when_they_say_so(said):
    assert says_no_today(said["talk"]) and not says_no_today(said["today"])


def test_meeting(said):
    assert asks_to_meet(said["meet"])
    assert home_in(said["home"], [RIYA], "Riya").kind == "my_home"


def test_reminders(said):
    assert asks_to_be_reminded(said["remind"]) and not asks_to_be_reminded(said["talk"])
    assert repeats_said(said["daily"]) == "daily"
    assert repeats_said(said["weekly"]) == "weekly"
    assert repeats_said(said["monthly"]) == "monthly"
    assert without_when(said["daily"]) == said["daily_what"]
    assert birthday_in(said["birthday"], TODAY) == date(2027, 1, 7)
    assert everyday.reminder_change(said["remove"]) == "remove"


def test_everyday_questions_and_changes(said):
    assert everyday.what_they_ask(said["what_said"]) == "what_they_said"
    assert everyday.what_they_ask(said["whom"]) == "whom_to_call"
    assert everyday.new_length(said["length"]) == 45
    assert shift_said(said["later"], []) == Shift("later", timedelta(hours=1))
    assert looks_like_a_fact(said["likes"])


def test_relatives_are_never_mixed_up(said):
    assert are_different(said["grandpa"], said["grandma"])


def test_hindi_twins_never_pass_for_their_own_words(said):
    assert only_their_words(in_hindi(said["today"]), said["today"]) is None


WORDS = Path(__file__).resolve().parents[3] / "frontend" / "src" / "voice" / "words" / "app"


@pytest.mark.parametrize("code", TABLES)
def test_the_lines_the_app_writes_are_understood(code):
    """The screens put these in the message box, so the agent has to know them."""
    app = (WORDS / f"{code}.ts").read_text(encoding="utf-8")

    def lines(key):
        found = re.findall(rf'\b{key}: [^`"\n]*[`"]([^`"]*)[`"]', app)
        assert found, key
        return [re.sub(r"\$\{(\w+)\}", "Riya", line) for line in found]

    for line in [*lines("scheduleLine"), *lines("talk"), lines("book")[-1], lines("music")[-1]]:
        assert asks_for_call(line) and not asks_to_meet(line), line
    for line in [*lines("planLine"), lines("outing")[-1]]:
        assert asks_to_meet(line) and not asks_for_call(line), line
    for line in [*lines("reminderLine"), *lines("reminderBlank")]:
        assert asks_to_be_reminded(line), line


def test_letters_that_can_be_typed_two_ways():
    # The last letter of "I'll call" in Malayalam, as older phones write it.
    assert in_hindi("ഫോണ്\u200d") == in_hindi("ഫോൺ") == "फोन"
    assert in_hindi("6ଟାରେ") == in_hindi("୬ ଟାରେ") == "6 बजे"
