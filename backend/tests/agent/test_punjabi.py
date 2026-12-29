"""Punjabi as it is said, read by the rules that are written for Hindi."""

import json
import re
import unicodedata
from datetime import date, time, timedelta
from pathlib import Path
from uuid import UUID

import pytest

from app.agent import everyday, replies
from app.agent.errands import asks_to_be_reminded, is_call, when_free
from app.agent.hear_fact import looks_like_a_fact
from app.agent.in_person import asks_for_call, asks_to_change, asks_to_meet
from app.agent.meeting_times import meal_in
from app.agent.names import is_name
from app.agent.outings import home_in
from app.agent.plain_words import (
    around_a_meal,
    days_in,
    days_ruled_out,
    hour_said,
    hour_said_after,
    hours_between,
    is_late,
    is_only_a_time,
    month_said,
    part_said,
    says_no_today,
    week_of_month,
)
from app.agent.punjabi import TWINS
from app.agent.relatives import are_different
from app.agent.repeats import birthday_in, repeats_said, without_when
from app.agent.shifts import Shift, says_same_time, shift_said
from app.agent.their_words import only_their_words
from app.agent.twins import in_hindi
from app.agent.wishes import looks_like_several
from app.voice.context import Person

TODAY = date(2026, 12, 25)
RIYA = Person(UUID(int=1), "Riya", "pa-IN")
NANA = Person(UUID(int=2), "Nana", "pa-IN")


def test_no_word_is_listed_twice():
    words = [word for spellings in TWINS for word in spellings.split("|")]
    assert len(words) == len(set(words))


def test_other_languages_are_left_as_they_are():
    for said in ("Call Dadi at 6", "शाम को फ़ोन करना", "ரியாவிடம் பேச வேண்டும்", "kal baat karni hai"):
        assert in_hindi(said) == said


def test_letters_typed_either_way_are_one_word():
    for form in ("NFC", "NFD"):
        assert in_hindi(unicodedata.normalize(form, "ਸ਼ਾਮ ਨੂੰ ਫ਼ੋਨ")) == "शाम को फोन"
    assert in_hindi("\u0a36\u0a3e\u0a2e") == in_hindi("\u0a38\u0a3e\u0a2e") == "शाम"


def test_a_word_inside_another_is_left_alone():
    assert in_hindi("ਨਾਲਾ ਕਾਲਜ ਦਿਨੇਸ਼").startswith("ਨਾਲਾ ਕਾਲਜ ")


def test_hindi_twins_never_pass_for_their_own_words():
    assert only_their_words("कल शाम", "ਕੱਲ੍ਹ ਸ਼ਾਮ") is None
    assert only_their_words("ਕੱਲ੍ਹ ਸ਼ਾਮ", "ਕੱਲ੍ਹ ਸ਼ਾਮ ਨੂੰ") == "ਕੱਲ੍ਹ ਸ਼ਾਮ"


@pytest.mark.parametrize(
    "said", ["ਹਾਂ", "ਹਾਂ ਜੀ", "ਹਾਂਜੀ", "ਆਹੋ", "ਠੀਕ ਹੈ", "ਹਾਂ, ਭੇਜ ਦਿਓ", "ਜੀ ਹਾਂ", "haanji"]
)
def test_yes(said):
    assert replies.is_yes(said) and not replies.is_no(said)


@pytest.mark.parametrize("said", ["ਨਹੀਂ", "ਨਹੀਂ ਜੀ", "ਨਾ ਜੀ", "ਰਹਿਣ ਦਿਓ", "ਛੱਡੋ", "ਜਾਣ ਦਿਓ"])
def test_no(said):
    assert replies.is_no(said) and not replies.is_yes(said)


@pytest.mark.parametrize("said", ["ਮੈਂ ਠੀਕ ਹਾਂ", "ਠੀਕ ਹਾਂ", "ਹਾਂ, ਪਰ ਐਤਵਾਰ ਨੂੰ", "ਕੀ ਹਾਲ ਹੈ"])
def test_neither(said):
    assert not replies.is_yes(said) and not replies.is_no(said)


@pytest.mark.parametrize(
    "said, talked",
    [
        ("ਹਾਂ, ਗੱਲ ਹੋ ਗਈ", True),
        ("ਗੱਲ ਹੋਈ", True),
        ("ਅਸੀਂ ਮਿਲੇ", True),
        ("ਗੱਲ ਨਹੀਂ ਹੋਈ", False),
        ("ਗੱਲ ਨਹੀਂ ਹੋ ਸਕੀ", False),
        ("ਫ਼ੋਨ ਨਹੀਂ ਚੁੱਕਿਆ", False),
        ("ਕੱਲ੍ਹ ਗੱਲ ਕਰਨੀ ਹੈ", None),
    ],
)
def test_did_you_talk(said, talked):
    assert replies.says_they_talked(said) is talked


@pytest.mark.parametrize(
    "said, kind",
    [
        ("ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ", "hello"),
        ("ਸਤ ਸ੍ਰੀ ਅਕਾਲ ਜੀ", "hello"),
        ("sat sri akal", "hello"),
        ("ਬਹੁਤ ਬਹੁਤ ਧੰਨਵਾਦ", "thanks"),
        ("ਸ਼ੁਕਰੀਆ", "thanks"),
        ("ਰੱਬ ਰਾਖਾ", "bye"),
        ("ਫਿਰ ਮਿਲਦੇ ਹਾਂ", "bye"),
        ("ਰੀਆ ਨਾਲ ਗੱਲ ਕਰਨੀ ਹੈ", None),
    ],
)
def test_small_talk(said, kind):
    assert everyday.small_talk(said) == kind


def test_everyday_questions_and_changes():
    assert everyday.what_they_ask("ਰੀਆ ਨੇ ਕੀ ਕਿਹਾ?") == "what_they_said"
    assert everyday.what_they_ask("ਕਿਸ ਨੂੰ ਫ਼ੋਨ ਕਰਾਂ?") == "whom_to_call"
    assert everyday.what_they_ask("ਮੇਰੀ ਅਗਲੀ ਕਾਲ ਕਦੋਂ ਹੈ?") == "next_call"
    assert everyday.reminder_change("ਦੁੱਧ ਵਾਲਾ ਰਿਮਾਈਂਡਰ ਹਟਾ ਦਿਓ") == "remove"
    assert everyday.reminder_change("ਰਿਮਾਈਂਡਰ ਸੋਮਵਾਰ ਲਈ ਬਦਲ ਦਿਓ") == "move"
    assert everyday.new_length("ਕਾਲ 45 ਮਿੰਟ ਦੀ ਕਰ ਦਿਓ") == 45
    assert everyday.new_length("ਕਾਲ ਅੱਧੇ ਘੰਟੇ ਦੀ ਕਰ ਦਿਓ") == 30
    assert everyday.stops_weekly("ਰੀਆ ਨਾਲ ਹਰ ਹਫ਼ਤੇ ਦੀ ਕਾਲ ਬੰਦ ਕਰੋ")


@pytest.mark.parametrize(
    "said, day",
    [
        ("ਅੱਜ", "today"),
        ("ਕੱਲ੍ਹ", "tomorrow"),
        ("ਕਲ੍ਹ", "tomorrow"),
        ("ਪਰਸੋਂ", "day_after_tomorrow"),
        ("ਸੋਮਵਾਰ", "monday"),
        ("ਮੰਗਲਵਾਰ", "tuesday"),
        ("ਬੁੱਧਵਾਰ", "wednesday"),
        ("ਵੀਰਵਾਰ", "thursday"),
        ("ਸ਼ੁੱਕਰਵਾਰ", "friday"),
        ("ਸ਼ਨੀਵਾਰ", "saturday"),
        ("ਐਤਵਾਰ", "sunday"),
        ("ਸੰਡੇ", "sunday"),
        ("ਵੀਕੈਂਡ", "weekend"),
    ],
)
def test_days(said, day):
    assert days_in(f"ਰੀਆ ਨਾਲ {said} ਨੂੰ ਗੱਲ ਕਰਨੀ ਹੈ") == [day]


def test_times_of_the_day():
    assert part_said("ਸਵੇਰੇ ਗੱਲ ਕਰਨੀ ਹੈ") == "morning"
    assert part_said("ਦੁਪਹਿਰੇ") == "afternoon"
    assert part_said("ਸ਼ਾਮ ਨੂੰ") == part_said("ਸ਼ਾਮੀਂ") == "evening"
    assert part_said("ਰਾਤੀਂ") == "night"
    assert hour_said("ਸ਼ਾਮ 6 ਵਜੇ", "evening") == time(18)
    assert hour_said("6 ਵਜੇ ਤੋਂ ਬਾਅਦ", "any") is None
    assert hour_said_after("6 ਵਜੇ ਤੋਂ ਬਾਅਦ", "any") == time(18)
    assert hours_between("4 ਤੋਂ 6 ਵਜੇ", "any") == (time(16), time(18))
    assert around_a_meal("ਦੁਪਹਿਰ ਦੇ ਖਾਣੇ ਤੋਂ ਬਾਅਦ") == (time(14), None)
    assert around_a_meal("ਰਾਤ ਦੇ ਖਾਣੇ ਤੋਂ ਪਹਿਲਾਂ") == (None, time(19, 30))
    assert is_only_a_time("5 ਵਜੇ") and is_only_a_time("ਕੱਲ੍ਹ ਸ਼ਾਮ")


def test_longer_times():
    assert days_ruled_out("ਐਤਵਾਰ ਛੱਡ ਕੇ ਕਿਸੇ ਵੀ ਦਿਨ") == ("sunday",)
    assert month_said("ਅਗਲੇ ਮਹੀਨੇ", TODAY) == (date(2027, 1, 1), date(2027, 1, 31))
    first = date(2027, 1, 1)
    assert week_of_month("ਜਨਵਰੀ ਦੇ ਪਹਿਲੇ ਹਫ਼ਤੇ", TODAY) == (first, first + timedelta(days=6))


@pytest.mark.parametrize(
    "number, name",
    enumerate("ਜਨਵਰੀ ਫ਼ਰਵਰੀ ਮਾਰਚ ਅਪ੍ਰੈਲ ਮਈ ਜੂਨ ਜੁਲਾਈ ਅਗਸਤ ਸਤੰਬਰ ਅਕਤੂਬਰ ਨਵੰਬਰ ਦਸੰਬਰ".split(), 1),
)
def test_birthdays_in_every_month(number, name):
    assert birthday_in(f"ਰੀਆ ਦਾ ਜਨਮਦਿਨ 7 {name} ਨੂੰ ਹੈ", TODAY) == date(2027, number, 7)


def test_today_is_only_there_when_they_say_so():
    assert says_no_today("ਮੈਨੂੰ ਦਾਦੀ ਨਾਲ ਗੱਲ ਕਰਨੀ ਹੈ")
    assert not says_no_today("ਅੱਜ ਦਾਦੀ ਨਾਲ ਗੱਲ ਕਰਨੀ ਹੈ")
    assert not says_no_today("ਹੁਣੇ ਦਾਦੀ ਨੂੰ ਫ਼ੋਨ ਕਰੋ")


@pytest.mark.parametrize(
    "said, repeats",
    [
        ("ਹਰ ਰੋਜ਼ ਸ਼ਾਮ ਨੂੰ", "daily"),
        ("ਹਰ ਐਤਵਾਰ ਨੂੰ", "weekly"),
        ("ਹਰ ਹਫ਼ਤੇ", "weekly"),
        ("ਹਰ ਮਹੀਨੇ", "monthly"),
        ("ਹਰ ਸਾਲ", "yearly"),
        ("ਐਤਵਾਰ ਨੂੰ", None),
    ],
)
def test_repeats(said, repeats):
    assert repeats_said(said) == repeats


def test_the_reminder_keeps_their_own_letters():
    assert without_when("ਹਰ ਰੋਜ਼ ਸ਼ਾਮ 6 ਵਜੇ ਦਵਾਈ ਲੈਣੀ ਹੈ") == "ਦਵਾਈ ਲੈਣੀ ਹੈ"
    assert without_when("ਕੱਲ੍ਹ ਸਵੇਰੇ ਦੁੱਧ ਲੈਣਾ") == "ਦੁੱਧ ਲੈਣਾ"


@pytest.mark.parametrize(
    "said",
    [
        "ਮੈਨੂੰ ਕੱਲ੍ਹ 6 ਵਜੇ ਯਾਦ ਕਰਾਉਣਾ",
        "ਯਾਦ ਕਰਵਾ ਦਿਓ",
        "ਯਾਦ ਦਿਵਾਓ ਕਿ ਦੁੱਧ ਲੈਣਾ ਹੈ",
        "ਯਾਦ ਕਰਾਓ",
        "yaad karva deo",
    ],
)
def test_reminders(said):
    assert asks_to_be_reminded(said)


def test_missing_someone_is_no_reminder():
    assert not asks_to_be_reminded("ਮੈਨੂੰ ਦਾਦੀ ਦੀ ਯਾਦ ਆਉਂਦੀ ਹੈ")


def test_calls_free_time_and_facts():
    assert is_call("ਰੀਆ ਨੂੰ ਫ਼ੋਨ ਕਰੋ")
    assert when_free("ਜਦੋਂ ਮੈਂ ਵਿਹਲਾ ਹੋਵਾਂ")
    assert looks_like_a_fact("ਦਾਦੀ ਨੂੰ ਸਵੇਰੇ ਗੱਲ ਕਰਨੀ ਪਸੰਦ ਹੈ")
    assert looks_like_several("ਕੱਲ੍ਹ ਦੁੱਧ ਲੈਣ ਦੀ ਯਾਦ ਕਰਾਓ ਅਤੇ ਰੀਆ ਨਾਲ ਗੱਲ ਕਰਨੀ ਹੈ")
    assert is_late("ਮੈਂ 10 ਮਿੰਟ ਲੇਟ ਹਾਂ")


@pytest.mark.parametrize(
    "said",
    [
        "ਰੀਆ ਨੂੰ ਮਿਲਣਾ ਹੈ",
        "ਰੀਆ ਨੂੰ ਐਤਵਾਰ ਨੂੰ ਬਲੂ ਟੋਕਾਈ ਵਿੱਚ ਮਿਲਣਾ ਹੈ",
        "ਇਸ ਹਫ਼ਤੇ ਰੀਆ ਨੂੰ ਮਿਲਣਾ ਹੈ, ਨਾਲ Diljit concert ਜਾਣ ਲਈ",
        "ਦਾਦੀ ਦੇ ਘਰ ਐਤਵਾਰ ਨੂੰ",
        "ਰੀਆ ਨਾਲ ਚਾਹ ਪੀਣ ਜਾਣਾ ਹੈ",
        "ਰੀਆ ਨਾਲ ਫ਼ਿਲਮ ਦੇਖਣ ਜਾਣਾ ਹੈ",
        "Riya nu milna hai",
    ],
)
def test_wishes_to_meet(said):
    assert asks_to_meet(said)


@pytest.mark.parametrize(
    "said",
    [
        "ਰੀਆ ਨਾਲ ਗੱਲ ਕਰਨੀ ਹੈ",
        "ਰੀਆ ਨੂੰ ਗੂਗਲ ਮੀਟ 'ਤੇ ਮਿਲਣਾ ਹੈ",
        "ਰੀਆ ਨੂੰ ਸਮਾਂ ਮਿਲਣਾ ਮੁਸ਼ਕਲ ਹੈ",
        "ਮੈਨੂੰ ਪੈਸੇ ਮਿਲਣੇ ਹਨ",
    ],
)
def test_other_wishes(said):
    assert not asks_to_meet(said)


def test_changes_meals_and_homes():
    assert asks_to_change("ਸਮਾਂ ਬਦਲੋ") and asks_for_call("ਵੀਡੀਓ ਕਾਲ")
    assert meal_in("ਰੀਆ ਨਾਲ ਲੰਚ") == "lunch"
    assert home_in("ਮੇਰੇ ਘਰ", [RIYA], "Riya").kind == "my_home"
    assert home_in("ਨਾਨਾ ਦੇ ਘਰ", [RIYA, NANA], "Nana").kind == "their_home"


def test_shifts():
    assert shift_said("ਇੱਕ ਘੰਟਾ ਬਾਅਦ ਕਰ ਦਿਓ", []) == Shift("later", timedelta(hours=1))
    assert shift_said("ਥੋੜ੍ਹਾ ਪਹਿਲਾਂ ਕਰ ਦਿਓ", []) == Shift("earlier")
    assert says_same_time("ਉਸੇ ਸਮੇਂ, ਸੋਮਵਾਰ ਨੂੰ")


def test_relatives_are_never_mixed_up():
    assert are_different("ਦਾਦਾ ਜੀ", "Dadi") and are_different("ਨਾਨੀ", "ਨਾਨਾ")
    assert not are_different("ਦਾਦੀ ਜੀ", "Dadi")
    assert are_different("ਮਾਸੜ", "Masi")
    assert is_name("ਦਾਦੀ ਜੀ", "Dadi") and not is_name("ਦਾਦਾ ਜੀ", "Dadi")


def test_the_lines_the_app_writes_are_understood():
    """The Punjabi screens put these in the message box, so the agent has to know them."""
    words = Path(__file__).resolve().parents[3] / "frontend" / "src"
    planning = (words / "features" / "nearby" / "words.ts").read_text(encoding="utf-8")
    line = re.findall(r"planLine: \(name\) => `([^`]*[\u0a00-\u0a7f][^`]*)`", planning)
    assert line and asks_to_meet(line[0].replace("${name}", "ਰੀਆ"))
    app = (words / "voice" / "words" / "pa.ts").read_text(encoding="utf-8")
    for key in ("reminderLine", "reminderBlank"):
        line = re.findall(rf"{key}: [^`\"]*[`\"]([^`\"]*)[`\"]", app)
        assert line and asks_to_be_reminded(line[0]), key


def test_the_phrases_for_the_ai_are_whole():
    phrases = Path(__file__).resolve().parents[1] / "phrases" / "punjabi.json"
    assert all(phrase["said"] for phrase in json.loads(phrases.read_text(encoding="utf-8")))
