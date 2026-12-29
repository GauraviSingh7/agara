"""Bengali as it is said, read by the rules that are written for Hindi."""

import json
import re
import unicodedata
from datetime import date, time
from pathlib import Path
from uuid import UUID

import pytest

from app.agent import everyday, replies
from app.agent.bengali import _TWINS
from app.agent.errands import asks_to_be_reminded, is_call, when_free
from app.agent.hear_fact import looks_like_a_fact
from app.agent.in_person import asks_for_call, asks_to_change, asks_to_meet
from app.agent.meeting_times import meal_in
from app.agent.names import is_name
from app.agent.outings import home_in
from app.agent.plain_words import (
    around_a_meal,
    days_in,
    hour_said,
    hour_said_after,
    hours_between,
    is_late,
    is_only_a_time,
    month_said,
    part_said,
    says_no_today,
)
from app.agent.repeats import birthday_in, repeats_said
from app.agent.their_words import only_their_words
from app.agent.twins import in_hindi
from app.voice.context import Person

TODAY = date(2026, 12, 25)
RIYA = Person(UUID(int=1), "Riya", "bn-IN")
NANA = Person(UUID(int=2), "Nana", "bn-IN")


def test_no_word_is_listed_twice():
    words = [word for spellings in _TWINS for word in spellings.split("|")]
    assert len(words) == len(set(words))


def test_other_languages_are_left_as_they_are():
    for said in ("Call Dadi at 6", "शाम को फ़ोन करना", "ਸ਼ਾਮ ਨੂੰ ਫ਼ੋਨ", "kal baat karni hai"):
        assert in_hindi(said) == in_hindi(in_hindi(said))
    assert in_hindi("Call Dadi at 6") == "Call Dadi at 6"
    assert in_hindi("शाम को फ़ोन करना") == "शाम को फ़ोन करना"


def test_letters_typed_either_way_are_one_word():
    # "য়" is one letter, or "য" and a dot below it.
    for form in ("NFC", "NFD"):
        assert in_hindi(unicodedata.normalize(form, "সময়")) == "समय"
    assert in_hindi("\u09df") == in_hindi("\u09af\u09bc")


def test_bengali_digits_and_the_clock():
    assert in_hindi("৬টায়") == "6 बजे"
    assert in_hindi("সন্ধ্যা ৭টা") == "शाम 7 बजे"
    assert in_hindi("৬টার পরে") == "6 बजे के बाद"
    assert in_hindi("১০টার আগে") == "10 बजे से पहले"


def test_a_word_inside_another_is_left_alone():
    # "মাসি" is an aunt, and not "মাস", a month.
    assert "মাসি" in in_hindi("মাসির সঙ্গে কথা বলতে চাই")


def test_hindi_twins_never_pass_for_their_own_words():
    assert only_their_words("कल शाम", "কাল সন্ধ্যা") is None


@pytest.mark.parametrize("said", ["হ্যাঁ", "হ্যাঁ, পাঠিয়ে দাও", "ঠিক আছে", "ওকে"])
def test_yes(said):
    assert replies.is_yes(said) and not replies.is_no(said)


@pytest.mark.parametrize("said", ["না", "থাক", "ছেড়ে দাও", "বাদ দাও"])
def test_no(said):
    assert replies.is_no(said) and not replies.is_yes(said)


@pytest.mark.parametrize("said", ["আমি ঠিক আছি", "হ্যাঁ, কিন্তু রবিবারে"])
def test_neither(said):
    assert not replies.is_yes(said) and not replies.is_no(said)


@pytest.mark.parametrize(
    "said, talked",
    [
        ("হ্যাঁ, কথা হয়েছে", True),
        ("কথা হল", True),
        ("কথা হয়নি", False),
        ("ফোন ধরেনি", False),
        ("কাল কথা বলতে চাই", None),
    ],
)
def test_did_you_talk(said, talked):
    assert replies.says_they_talked(said) is talked


@pytest.mark.parametrize(
    "said, kind",
    [
        ("নমস্কার", "hello"),
        ("অনেক ধন্যবাদ", "thanks"),
        ("আবার দেখা হবে", "bye"),
        ("রিয়ার সঙ্গে কথা বলতে চাই", None),
    ],
)
def test_small_talk(said, kind):
    assert everyday.small_talk(said) == kind


def test_everyday_questions_and_changes():
    assert everyday.what_they_ask("কাকে ফোন করব?") == "whom_to_call"
    assert everyday.what_they_ask("আমার পরের কল কখন?") == "next_call"
    assert everyday.reminder_change("দুধের রিমাইন্ডারটা সরিয়ে দাও") == "remove"
    assert everyday.new_length("কলটা ৪৫ মিনিটের করে দাও") == 45
    assert everyday.new_length("কলটা আধ ঘণ্টার করে দাও") == 30


@pytest.mark.parametrize(
    "said, day",
    [
        ("আজ", "today"),
        ("কাল", "tomorrow"),
        ("পরশু", "day_after_tomorrow"),
        ("সোমবার", "monday"),
        ("মঙ্গলবার", "tuesday"),
        ("বুধবার", "wednesday"),
        ("বৃহস্পতিবার", "thursday"),
        ("শুক্রবার", "friday"),
        ("শনিবার", "saturday"),
        ("রবিবারে", "sunday"),
        ("রোববার", "sunday"),
    ],
)
def test_days(said, day):
    assert days_in(f"রিয়ার সঙ্গে {said} কথা বলতে চাই") == [day]


def test_times_of_the_day():
    assert part_said("সকালে কথা বলতে চাই") == "morning"
    assert part_said("দুপুরে") == "afternoon"
    assert part_said("সন্ধ্যায়") == part_said("সন্ধেবেলা") == "evening"
    assert part_said("রাতে") == "night"
    assert hour_said("সন্ধ্যা ৬টায়", "evening") == time(18)
    assert hour_said_after("৬টার পরে", "any") == time(18)
    assert hours_between("৪টে থেকে ৬টা", "any") == (time(16), time(18))
    assert around_a_meal("দুপুরের খাওয়ার পরে") == (time(14), None)
    assert is_only_a_time("৫টায়") and is_only_a_time("কাল সন্ধ্যায়")


def test_months():
    assert month_said("পরের মাসে", TODAY) == (date(2027, 1, 1), date(2027, 1, 31))


@pytest.mark.parametrize(
    "number, name",
    enumerate(
        "জানুয়ারি ফেব্রুয়ারি মার্চ এপ্রিল মে জুন জুলাই আগস্ট সেপ্টেম্বর অক্টোবর নভেম্বর ডিসেম্বর".split(),
        1,
    ),
)
def test_birthdays_in_every_month(number, name):
    assert birthday_in(f"রিয়ার জন্মদিন ৭ {name}", TODAY) == date(2027, number, 7)


def test_today_is_only_there_when_they_say_so():
    assert says_no_today("দিদার সঙ্গে কথা বলতে চাই")
    assert not says_no_today("আজ দিদার সঙ্গে কথা বলতে চাই")
    assert not says_no_today("এখনই দিদাকে ফোন করো")


@pytest.mark.parametrize(
    "said, repeats",
    [
        ("প্রতিদিন সন্ধ্যায়", "daily"),
        ("প্রতি রবিবার", "weekly"),
        ("প্রতি সপ্তাহে", "weekly"),
        ("প্রতি মাসে", "monthly"),
        ("প্রতি বছর", "yearly"),
        ("রবিবারে", None),
    ],
)
def test_repeats(said, repeats):
    assert repeats_said(said) == repeats


@pytest.mark.parametrize(
    "said",
    ["কাল ৬টায় আমাকে মনে করিয়ে দিও", "মনে করিয়ে দাও যে দুধ আনতে হবে", "mone koriye dio"],
)
def test_reminders(said):
    assert asks_to_be_reminded(said)


def test_missing_someone_is_no_reminder():
    assert not asks_to_be_reminded("দিদার কথা খুব মনে পড়ে")


def test_calls_free_time_and_facts():
    assert is_call("রিয়াকে ফোন করো")
    assert when_free("যখন আমি ফাঁকা থাকব")
    assert looks_like_a_fact("দিদার সকালে কথা বলতে ভালো লাগে") or looks_like_a_fact(
        "দিদা সকালে কথা বলা পছন্দ করেন"
    )
    assert is_late("আমার ১০ মিনিট দেরি হবে")


@pytest.mark.parametrize(
    "said",
    [
        "রিয়ার সঙ্গে দেখা করতে চাই",
        "রবিবারে রিয়ার সঙ্গে দেখা করতে চাই",
        "রিয়ার সঙ্গে সিনেমা দেখতে যেতে চাই",
        "Riyar sathe dekha korte chai",
    ],
)
def test_wishes_to_meet(said):
    assert asks_to_meet(said)


@pytest.mark.parametrize("said", ["রিয়ার সঙ্গে কথা বলতে চাই", "রিয়াকে ফোন করো"])
def test_other_wishes(said):
    assert not asks_to_meet(said)


def test_changes_meals_and_homes():
    assert asks_to_change("সময়টা বদলে দাও") and asks_for_call("ভিডিও কল")
    assert meal_in("রিয়ার সঙ্গে লাঞ্চ") == "lunch"
    assert home_in("আমার বাড়িতে", [RIYA], "Riya").kind == "my_home"
    assert home_in("নানার বাড়িতে", [RIYA, NANA], "Nana").kind == "their_home"


def test_names_in_bengali_letters():
    assert is_name("রিয়া", "Riya")


def test_the_lines_the_app_writes_are_understood():
    """The Bengali screens put these in the message box, so the agent has to know them."""
    words = Path(__file__).resolve().parents[3] / "frontend" / "src"
    planning = (words / "features" / "nearby" / "words.ts").read_text(encoding="utf-8")
    line = re.findall(r"planLine: \(name\) => `([^`]*[\u0980-\u09ff][^`]*)`", planning)
    assert line and asks_to_meet(line[0].replace("${name}", "রিয়া"))
    app = (words / "voice" / "words" / "bn.ts").read_text(encoding="utf-8")
    for key in ("reminderLine", "reminderBlank"):
        line = re.findall(rf"{key}: [^`\"]*[`\"]([^`\"]*)[`\"]", app)
        assert line and asks_to_be_reminded(line[0].replace("${name}", "রিয়া")), key
    board = (words / "features" / "board" / "words.ts").read_text(encoding="utf-8")
    talk = re.findall(r"talk: \(name, title\) => `([^`]*[\u0980-\u09ff][^`]*)`", board)
    said = talk[0].replace("${name}", "Riya").replace("${title}", "The Hobbit")
    assert asks_for_call(said) and not asks_to_meet(said)
    outing = re.findall(r"outing: `([^`]*[\u0980-\u09ff][^`]*)`", board)
    assert asks_to_meet(outing[0].replace("${name}", "Riya").replace("${title}", "Kala Ghoda"))


def test_the_phrases_for_the_ai_are_whole():
    phrases = Path(__file__).resolve().parents[1] / "phrases" / "bengali.json"
    assert all(phrase["said"] for phrase in json.loads(phrases.read_text(encoding="utf-8")))


def test_a_near_day_the_ai_left_out_is_taken_from_their_words_in_bengali_only():
    """Bengali "কাল" is yesterday and tomorrow both, so the AI may leave it out."""
    from app.agent.understand import when_of

    assert when_of({"at": "18:00"}, "কাল ৬টায় মনে করিয়ে দিও", TODAY).day == "tomorrow"
    assert when_of({"part": "evening"}, "কাল সন্ধ্যায় রিয়ার সঙ্গে কথা বলতে চাই", TODAY).day == "tomorrow"
    assert when_of({"at": "18:00"}, "৬টায় মনে করিয়ে দিও", TODAY).day == "any"
    # Elsewhere a day the AI left out stays out: "Riya is busy tomorrow" is no request.
    assert when_of({}, "Riya is busy tomorrow", TODAY).day == "any"
