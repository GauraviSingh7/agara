"""The checks around the AI, and the hours a habit covers."""

import asyncio
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from app.agent.hear_fact import hear_fact, hear_facts, looks_like_a_fact
from app.agent.times import When, usual_windows
from app.features.moments.models import Window

from ..conftest import DADI
from ..fakes import FakeReader

INDIA = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 12, 25, 18, 0, tzinfo=INDIA)


def hear(said, **filled):
    reader = FakeReader()
    usual = {"intent": "remember", "name_said": "Dadi", "person": "Dadi", "about": "good_time"}
    reader.filled = usual | filled
    return asyncio.run(hear_fact(reader, said, [DADI], NOW))


@pytest.mark.parametrize(
    "said, filled, when",
    [
        # The AI took this for the opposite.
        ("Dadi is only free on weekends", {"day": "weekdays"}, When("weekend")),
        ("Dadi is busy on weekdays", {"day": "any"}, When(not_days=("weekend",))),
        ("Dadi is free after 6", {}, When(after=time(18))),
        ("Dadi works 9 to 5", {}, When(after=time(9), before=time(17))),
        # One date is not a habit.
        ("Dadi likes mornings", {"part": "morning", "date": "2026-12-28"}, When(part="morning")),
    ],
)
def test_hours_and_days(said, filled, when):
    assert hear(said, **filled).when == when


def test_only_what_makes_sense():
    assert hear("Dadi se baat karni hai", intent="other") is None
    # No hours in it, and nobody asked to keep it.
    assert hear("Dadi loves long calls") is None
    assert hear("Dadi's birthday is 5 January").about == "note"
    # The AI picked somebody nobody named, and mixed up two grandparents.
    assert hear("Prefers mornings", part="morning").person is None
    assert hear("Dada prefers mornings", name_said="Dada", part="morning").person is None


@pytest.mark.parametrize(
    "said, looks",
    [
        ("Riya prefers evenings", True),
        ("दादी को शाम पसंद है", True),
        ("What do you remember about her?", True),
        ("I want to talk to Riya on Sunday", False),
        ("Dadi se kal baat karni hai", False),
        ("yes", False),
        ("Riya would like to talk on Sunday", False),
        ("Dadi nau baje so jaati hain", True),
    ],
)
def test_most_messages_need_no_third_look(said, looks):
    assert looks_like_a_fact(said) is looks


@pytest.mark.parametrize(
    "when, hours",
    [
        (When(part="evening"), "26 17-21, 27 17-21, 28 17-21"),
        (When("sunday"), "27 08-22"),
        (When("weekend", after=time(20)), "26 20-22, 27 20-22"),
        (When(not_days=("weekend",), before=time(10)), "28 08-10"),
        (When("friday"), ""),
    ],
)
def test_the_hours_a_habit_covers(when, hours):
    saturday = datetime.combine(date(2026, 12, 26), time(9), INDIA)
    window = Window(saturday, saturday.replace(day=28, hour=20))
    found = usual_windows(when, [window], INDIA)
    assert ", ".join(f"{w.start:%d %H}-{w.end:%H}" for w in found) == hours


@pytest.mark.parametrize(
    "said, asked",
    [
        ("She prefers mornings", "Dadi prefers mornings"),
        ("Her birthday is 5 January", "Dadi's birthday is 5 January"),
        ("Unko subah pasand hai", "Dadi ko subah pasand hai"),
        ("वो शाम को ख़ाली रहती हैं", "Dadi शाम को ख़ाली रहती हैं"),
        ("Dadi says she likes mornings", "Dadi says she likes mornings"),
    ],
)
def test_she_is_read_as_the_person_talked_about_last(said, asked):
    heard = []

    class Reader:
        async def fill_in(self, form, instructions, message):
            heard.append(message)
            return {"intent": "other"}

    asyncio.run(hear_facts(Reader(), said, [DADI], NOW, DADI))
    assert heard == [asked]
