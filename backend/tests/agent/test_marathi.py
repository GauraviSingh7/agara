"""Marathi as it is said, read by the rules that are written for Hindi."""

import asyncio
import re
from datetime import date, datetime, time, timedelta
from pathlib import Path
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.agent import everyday, replies
from app.agent.errands import asks_to_be_reminded, is_call, when_free
from app.agent.hear_fact import looks_like_a_fact
from app.agent.in_person import asks_for_call, asks_to_change, asks_to_meet
from app.agent.marathi import TWINS
from app.agent.meeting_times import meal_in
from app.agent.names import is_name, names_in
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
from app.agent.relatives import are_different
from app.agent.repeats import birthday_in, repeats_said, without_when
from app.agent.shifts import Shift, says_same_time, shift_said
from app.agent.their_words import only_their_words
from app.agent.twins import in_hindi
from app.agent.understand import understand
from app.agent.wishes import looks_like_several
from app.voice.context import Person

TODAY = date(2026, 12, 25)
RIYA = Person(UUID(int=1), "Riya", "mr-IN")
NANA = Person(UUID(int=2), "Nana", "mr-IN")
AJOBA = Person(UUID(int=3), "Ajoba", "mr-IN")


def test_no_word_is_listed_twice():
    words = [word for spellings in TWINS for word in spellings.split("|")]
    assert len(words) == len(set(words))


@pytest.mark.parametrize(
    "said",
    [
        "रिया या दादी से बात करनी है",
        "वह रोज़ शाम को आता है",
        "दवाई हो गई क्या",
        "ते",
        "घर मे बात करनी है",
        "काढा पीने का रिमाइंडर",
        "मैं सुबह जागा",
    ],
)
def test_hindi_is_left_as_it_is(said):
    """The two share their letters, and these words mean something else in each."""
    assert in_hindi(said) == said


def test_hindi_twins_never_pass_for_their_own_words():
    assert only_their_words("कल शाम", "उद्या संध्याकाळी") is None


@pytest.mark.parametrize("said", ["हो", "हो, पाठवा", "होय", "ठीक आहे", "हो ठीक आहे"])
def test_yes(said):
    assert replies.is_yes(said) and not replies.is_no(said)


@pytest.mark.parametrize("said", ["नाही", "नको", "राहू द्या", "जाऊ दे", "सोडून द्या"])
def test_no(said):
    assert replies.is_no(said) and not replies.is_yes(said)


@pytest.mark.parametrize("said", ["हो गया", "हो सकता है", "हो, पण रविवारी", "मी ठीक आहे"])
def test_neither(said):
    assert not replies.is_yes(said) and not replies.is_no(said)


@pytest.mark.parametrize(
    "said, talked",
    [
        ("हो, बोलणं झालं", True),
        ("आम्ही बोललो", True),
        ("आम्ही भेटलो", True),
        ("बोलणं झालं नाही", False),
        ("फोन उचलला नाही", False),
        ("उद्या बोलायचं आहे", None),
    ],
)
def test_did_you_talk(said, talked):
    assert replies.says_they_talked(said) is talked


@pytest.mark.parametrize(
    "said, kind",
    [
        ("नमस्कार", "hello"),
        ("राम राम", "hello"),
        ("खूप खूप आभार", "thanks"),
        ("छान", "thanks"),
        ("पुन्हा भेटू", "bye"),
        ("रियाशी बोलायचं आहे", None),
    ],
)
def test_small_talk(said, kind):
    assert everyday.small_talk(said) == kind


def test_everyday_questions_and_changes():
    assert everyday.what_they_ask("रिया काय म्हणाली?") == "what_they_said"
    assert everyday.what_they_ask("कोणाला फोन करू?") == "whom_to_call"
    assert everyday.what_they_ask("माझा पुढचा कॉल कधी आहे?") == "next_call"
    assert everyday.reminder_change("दुधाचा रिमाइंडर काढून टाका") == "remove"
    assert everyday.reminder_change("रिमाइंडर सोमवारी बदला") == "move"
    assert everyday.new_length("कॉल 45 मिनिटांचा करा") == 45
    assert everyday.new_length("कॉल अर्ध्या तासाचा करा") == 30
    assert everyday.stops_weekly("रियासोबतचा दर आठवड्याचा कॉल बंद करा")


@pytest.mark.parametrize(
    "said, day",
    [
        ("आज", "today"),
        ("उद्या", "tomorrow"),
        ("परवा", "day_after_tomorrow"),
        ("सोमवारी", "monday"),
        ("मंगळवारी", "tuesday"),
        ("बुधवारी", "wednesday"),
        ("गुरुवारी", "thursday"),
        ("शुक्रवारी", "friday"),
        ("शनिवारी", "saturday"),
        ("रविवारी", "sunday"),
        ("वीकेंडला", "weekend"),
        ("संडेला", "sunday"),
        ("फ्रायडेला", "friday"),
    ],
)
def test_days(said, day):
    assert days_in(f"रियाशी {said} बोलायचं आहे") == [day]


def test_times_of_the_day():
    assert part_said("सकाळी बोलायचं आहे") == "morning"
    assert part_said("दुपारी") == "afternoon"
    assert part_said("संध्याकाळी") == "evening"
    assert part_said("इव्हिनिंगला") == "evening"
    assert part_said("रात्री") == "night"
    assert hour_said("संध्याकाळी 6 वाजता", "evening") == time(18)
    assert hour_said("6 वाजल्यानंतर", "any") is None
    assert hour_said_after("6 वाजल्यानंतर", "any") == time(18)
    assert hours_between("4 ते 6 वाजता", "any") == (time(16), time(18))
    assert around_a_meal("दुपारच्या जेवणानंतर") == (time(14), None)
    assert around_a_meal("रात्रीच्या जेवणाआधी") == (None, time(19, 30))
    assert is_only_a_time("5 वाजता") and is_only_a_time("उद्या संध्याकाळी")


def test_longer_times():
    assert days_ruled_out("रविवार सोडून कोणत्याही दिवशी") == ("sunday",)
    assert month_said("पुढच्या महिन्यात", TODAY) == (date(2027, 1, 1), date(2027, 1, 31))
    first = date(2027, 1, 1)
    week = (first, first + timedelta(days=6))
    assert week_of_month("जानेवारीच्या पहिल्या आठवड्यात", TODAY) == week


@pytest.mark.parametrize(
    "number, name",
    enumerate(
        "जानेवारीला फेब्रुवारीला मार्चला एप्रिलला मे जूनला जुलैला ऑगस्टला सप्टेंबरला ऑक्टोबरला "
        "नोव्हेंबरला डिसेंबरला".split(),
        1,
    ),
)
def test_birthdays_in_every_month(number, name):
    assert birthday_in(f"रियाचा वाढदिवस 7 {name} आहे", TODAY) == date(2027, number, 7)


def test_today_is_only_there_when_they_say_so():
    assert says_no_today("मला आजीशी बोलायचं आहे")
    assert not says_no_today("आज आजीशी बोलायचं आहे")
    assert not says_no_today("आता आजीला फोन करा")


@pytest.mark.parametrize(
    "said, repeats",
    [
        ("दररोज संध्याकाळी", "daily"),
        ("दर रविवारी", "weekly"),
        ("दर आठवड्याला", "weekly"),
        ("दर महिन्याला", "monthly"),
        ("दर वर्षी", "yearly"),
        ("रविवारी", None),
    ],
)
def test_repeats(said, repeats):
    assert repeats_said(said) == repeats


def test_the_reminder_keeps_their_own_words():
    assert without_when("दररोज संध्याकाळी 6 वाजता औषध घ्यायचं") == "औषध घ्यायचं"
    assert without_when("उद्या सकाळी दूध आणायचं") == "दूध आणायचं"


@pytest.mark.parametrize(
    "said", ["मला उद्या 6 वाजता आठवण करा", "आठवण करून द्या", "दूध आणायची आठवण करून दे"]
)
def test_reminders(said):
    assert asks_to_be_reminded(said)


def test_missing_someone_is_no_reminder():
    assert not asks_to_be_reminded("मला आजीची आठवण येते")


def test_calls_free_time_and_facts():
    assert is_call("रियाला फोन करा")
    assert when_free("जेव्हा मी मोकळा असेन")
    assert looks_like_a_fact("आजीला सकाळी बोलायला आवडतं")
    assert looks_like_several("उद्या दूध आणायची आठवण करा आणि रियाशी बोलायचं आहे")
    assert is_late("मला 10 मिनिटे उशीर होईल")


@pytest.mark.parametrize(
    "said",
    [
        "रियाला भेटायचं आहे",
        "Riya यांना भेटायचं आहे",
        "रियाला रविवारी ब्लू टोकाईमध्ये भेटायचं आहे",
        "रविवारी आजीच्या घरी",
        "रियासोबत चहा प्यायला जायचं आहे",
        "रियासोबत चित्रपट बघायला जायचं आहे",
        "या आठवड्यात Riya यांना भेटायचं आहे, सोबत Kala Ghoda Festival ला जाण्यासाठी",
    ],
)
def test_wishes_to_meet(said):
    assert asks_to_meet(said)


@pytest.mark.parametrize(
    "said",
    [
        "रियाशी बोलायचं आहे",
        "रियाला गूगल मीट वर भेटायचं आहे",
        "या आठवड्यात Riya यांच्याशी The Hobbit बद्दल बोलायचं आहे",
    ],
)
def test_wishes_to_talk(said):
    assert not asks_to_meet(said)


@pytest.mark.parametrize(
    ("said", "words", "intent", "sent"),
    [
        ("Riya ला भेटायचं आहे", "ला भेटायचं आहे", "find_moment", None),
        ("Riya शी बोलायचं आहे", "शी बोलायचं आहे", "find_moment", None),
        ("Riya ला सांगा मी पोहोचलो", "मी पोहोचलो", "send_thought", "मी पोहोचलो"),
    ],
)
def test_the_ending_of_a_name_begins_no_message(said, words, intent, sent):
    class Reader:
        async def fill_in(self, form, instructions, message):
            filled = {"intent": "send_thought", "name_said": "Riya", "person": "Riya"}
            return filled | {"words_to_send": words}

    now = datetime(2026, 12, 25, 11, tzinfo=ZoneInfo("Asia/Kolkata"))
    got = asyncio.run(understand(Reader(), said, [RIYA], now))
    assert (got.intent, got.words_to_send, got.person_id) == (intent, sent, RIYA.id)


def test_changes_meals_and_homes():
    assert asks_to_change("वेळ बदला") and asks_for_call("व्हिडिओ कॉल")
    assert meal_in("रियासोबत दुपारचं जेवण") == "lunch"
    assert home_in("माझ्या घरी", [RIYA], "Riya").kind == "my_home"
    assert home_in("नानांच्या घरी", [RIYA, NANA], "Nana").kind == "their_home"


def test_shifts():
    assert shift_said("एक तास नंतर करा", []) == Shift("later", timedelta(hours=1))
    assert shift_said("थोडं आधी करा", []) == Shift("earlier")
    assert says_same_time("त्याच वेळी, सोमवारी")


def test_names_with_their_endings():
    people = [RIYA, NANA, AJOBA]
    for said, person in [
        ("रियासोबत", RIYA),
        ("रियाच्याशी", RIYA),
        ("नानांशी", NANA),
        ("आजोबांना", AJOBA),
    ]:
        assert list(names_in(f"{said} बोलायचं आहे", people).values()) == [person], said


def test_relatives_are_never_mixed_up():
    assert are_different("आजोबा", "Aji") and are_different("आजी", "Ajoba")
    assert not are_different("मावशी", "Mausi") and not are_different("काका", "Chacha")
    # With an ending too: "with Grandpa" was once taken for Nana.
    assert are_different("आजोबांशी", "Nana") and are_different("नानांशी", "Nani")
    assert not are_different("नानांशी", "Nana") and not are_different("नाना", "Nana")
    assert is_name("आजी", "Aji") and not is_name("आजोबा", "Aji")


def test_the_lines_the_app_writes_are_understood():
    """The Marathi screens put these in the message box, so the agent has to know them."""
    words = Path(__file__).resolve().parents[3] / "frontend" / "src"
    planning = (words / "features" / "nearby" / "words.ts").read_text(encoding="utf-8")
    [line] = re.findall(r"planLine: \(name\) => `([^`]*भेटायचं[^`]*)`", planning)
    assert asks_to_meet(line.replace("${name}", "रिया"))
    app = (words / "voice" / "words" / "mr.ts").read_text(encoding="utf-8")
    for key in ("reminderLine", "reminderBlank"):
        [line] = re.findall(rf"{key}: [^`\"]*[`\"]([^`\"]*)[`\"]", app)
        assert asks_to_be_reminded(line), key
