"""The place to meet, with a stand-in for the AI. How well the real one reads the same sentences is
measured by `app.agent.check_phrases`."""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.agent import check_phrases
from app.agent.everyday import small_talk
from app.agent.in_person import asks_to_meet
from app.agent.meeting_times import meal_in, minutes_to_meet, windows_to_meet
from app.agent.several import for_each
from app.agent.times import When
from app.agent.understand import Request, understand
from app.features.moments.models import Place
from app.voice.context import Person
from app.voice.sarvam import SpeechError

from ..fakes import FakeReader

NOW = datetime(2026, 12, 25, 11, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
PEOPLE = [
    Person(UUID(int=number), name, "hi-IN") for number, name in enumerate(["Dadi", "Riya", "Nana"])
]
PHRASES = json.loads((Path(__file__).parents[1] / "phrases" / "outings.json").read_text())
# The sentences that are read as a request for a time, and so carry a meeting or none.
FOR_A_TIME = [
    p
    for p in PHRASES
    if p.get("intent", "find_moment") == "find_moment" and not {"about", "goodbye"} & p.keys()
]


def read(said, person="Riya", earlier=None, **filled) -> Request:
    reader = FakeReader()
    reader.filled = {"name_said": person, "person": person or "nobody"} | filled
    return asyncio.run(understand(reader, said, PEOPLE, NOW, earlier))


def what_the_ai_says(phrase: dict) -> dict:
    where = phrase["meeting"] or "not_said"
    where = "not_said" if where == "open" else where
    return {"where": where, "place_said": phrase.get("place")}


@pytest.mark.parametrize("phrase", PHRASES, ids=lambda p: p["said"])
def test_the_word_rule(phrase):
    if phrase.get("intent") or phrase.get("about"):
        return  # settled by what they ask for, and not by the rule
    if phrase.get("goodbye"):
        assert small_talk(phrase["said"]) == "bye"
        return
    assert asks_to_meet(phrase["said"]) == bool(phrase["meeting"])


@pytest.mark.parametrize("phrase", FOR_A_TIME, ids=lambda p: p["said"])
def test_the_meeting_and_its_place(phrase):
    request = read(phrase["said"], phrase.get("person"), **what_the_ai_says(phrase))
    meeting = request.meeting
    assert (meeting and meeting.kind) == phrase["meeting"]
    assert (meeting and meeting.words) == phrase.get("place")


@pytest.mark.parametrize(
    "said, place",
    [
        ("Meet Riya on Saturday", "Blue Tokai"),  # nobody said that
        ("Meet Riya on Saturday", "Saturday"),
        ("Meet Riya at 5 pm", "at 5 pm"),
        ("Meet Riya and Dadi on Saturday", "Dadi"),
        ("Meet Riya at " + "very " * 15 + "long cafe", "very " * 15 + "long cafe"),
        ("Find us a nice cafe to meet Riya", "a nice cafe"),
    ],
)
def test_the_place_is_left_open_unless_it_is_their_own_words(said, place):
    assert read(said, where="named", place_said=place).meeting == Place("open")


def test_looking_for_a_cafe_plans_a_meeting_with_the_place_open():
    request = read("Find a nice cafe for me and Riya on Sunday", where="not_said")
    assert request.meeting == Place("open")


def test_a_third_persons_home_stays_in_their_words():
    request = read("Meet Riya at Nana's house on Sunday", day="sunday")
    assert request.person_id == PEOPLE[1].id
    assert request.meeting == Place("named", "Nana's house")


@pytest.mark.parametrize(
    "said, filled, field, expected",
    [
        ("Meet Riya at 11 East Street Cafe", {"at": "11:00"}, "at", None),
        ("Meet Riya at Evening Star Cafe", {"part": "evening"}, "part", "any"),
        ("Meet Riya at Sunday Soul Cafe", {"day": "sunday"}, "day", "any"),
    ],
)
def test_no_hour_or_day_is_read_out_of_the_places_name(said, filled, field, expected):
    words = said.removeprefix("Meet Riya at ")
    request = read(said, where="named", place_said=words, **filled)
    assert request.meeting.words == words
    assert getattr(request.when, field) == expected


def test_a_name_inside_the_place_is_nobody_to_ask():
    request = read("Meet at Dadi's Kitchen", "Dadi", where="named", place_said="Dadi's Kitchen")
    assert request.person_id is None and request.name_said is None


def test_a_follow_up_keeps_the_place_and_a_call_clears_it():
    first = read("Meet Riya at Blue Tokai", where="named", place_said="Blue Tokai")
    later = read("No, Sunday", earlier=first, day="sunday", is_new_request=False)
    assert later.meeting == first.meeting
    called = read("a call then", earlier=first, is_new_request=False)
    assert called.meeting is None


def test_every_week_is_only_once_for_a_meeting():
    request = read("Meet Riya every Sunday", day="sunday")
    assert request.meeting and request.is_only_once and request.repeats is None


def test_each_of_several_gets_the_meeting():
    whole = Request(meeting=Place("named", "Blue Tokai"), meal="lunch")
    parts = [(PEOPLE[0], "Dadi"), (PEOPLE[1], "Riya")]
    found = asyncio.run(for_each(FakeReader(), "Dadi and Riya", whole, parts, NOW))
    assert [(r.meeting, r.meal) for r in found] == [(whole.meeting, "lunch")] * 2


def test_the_second_form_is_asked_only_for_a_meeting():
    class Counting(FakeReader):
        forms = 0

        async def fill_in(self, form, instructions, said):
            self.forms += "place_said" in form["properties"]
            return await super().fill_in(form, instructions, said)

    reader = Counting()
    asyncio.run(understand(reader, "Call Riya on Sunday", PEOPLE, NOW))
    assert reader.forms == 0
    asyncio.run(understand(reader, "Meet Riya on Sunday", PEOPLE, NOW))
    assert reader.forms == 1


def test_the_place_is_left_open_when_only_that_form_fails():
    class NoPlace(FakeReader):
        async def fill_in(self, form, instructions, said):
            if "place_said" in form["properties"]:
                raise SpeechError("unreachable")
            return await super().fill_in(form, instructions, said)

    reader = NoPlace()
    reader.filled = {"name_said": "Riya", "person": "Riya"}
    request = asyncio.run(understand(reader, "Meet Riya at Blue Tokai", PEOPLE, NOW))
    assert request.meeting == Place("open")


@pytest.mark.parametrize(
    "said, when, minutes",
    [
        (None, When(), 90),
        (None, When(at=datetime(2026, 1, 1, 21).time()), 60),
        (None, When(at=datetime(2026, 1, 1, 21, 30).time()), 45),
        (120, When(at=datetime(2026, 1, 1, 21).time()), 120),
    ],
)
def test_how_long_a_meeting_is(said, when, minutes):
    assert minutes_to_meet(said, when) == minutes


@pytest.mark.parametrize(
    "said, meal",
    [("lunch with Riya", "lunch"), ("after lunch", None), ("रिया के साथ चाय", "coffee")],
)
def test_the_meal(said, meal):
    assert meal_in(said) == meal


def test_an_afternoon_narrows_the_hours_of_lunch():
    [window] = windows_to_meet(When("sunday", part="afternoon"), "lunch", 90, NOW)
    assert (window.start.hour, window.start.minute, window.end.hour) == (12, 30, 15)


def test_today_leaves_two_hours_to_get_there():
    [window] = windows_to_meet(When("today"), None, 90, NOW)
    assert window.start.hour == 13


@pytest.mark.parametrize("phrase", PHRASES, ids=lambda p: p["said"])
def test_the_paid_check_reads_every_sentence(phrase):
    """With the stand-in, so that nothing is spent to find a slip in the check itself."""
    reader = FakeReader()
    person = phrase.get("person")
    reader.filled = {"name_said": person, "person": person or "nobody"}
    if phrase.get("meeting"):
        reader.filled |= what_the_ai_says(phrase)
    assert isinstance(asyncio.run(check_phrases.wrong_outings(reader, phrase)), dict)


def test_the_rule_leaves_the_older_sentences_as_they_were():
    """Of the other phrase files, only those that truly ask to meet are sent to the second form."""
    folder = Path(__file__).parents[1] / "phrases"
    picked = {
        said
        for path in folder.glob("*.json")
        if path.stem != "outings"
        for row in json.loads(path.read_text())
        for said in (row.get("said"), row.get("after_saying"))
        if said and asks_to_meet(said)
    }
    assert picked == {
        "शनिवार को दोपहर में नाना से मिलना है",
        "Let's meet Riya at a cafe on Saturday",
        "I want to grab coffee with Riya this weekend",
        "Itvaar ko Dadi se milte hain",
    }
