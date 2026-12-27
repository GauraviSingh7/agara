"""Moving a call by the clock, and never the wrong way."""

from datetime import date, datetime, time, timedelta
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.agent.shifts import Shift, says_same_time, shift_said, shifted
from app.agent.times import When
from app.voice.context import Person

INDIA = ZoneInfo("Asia/Kolkata")
PEOPLE = [Person(UUID(int=1), "Riya", "en-IN")]
HOUR, HALF = timedelta(hours=1), timedelta(minutes=30)


@pytest.mark.parametrize(
    ("said", "side", "by"),
    [
        ("can we push it by an hour?", "later", HOUR),
        ("make it earlier", "earlier", None),
        ("an hour later please", "later", HOUR),
        ("30 minutes earlier", "earlier", HALF),
        ("move the call with Riya half an hour later", "later", HALF),
        ("prepone it by 2 hours", "earlier", 2 * HOUR),
        ("thoda jaldi kar do", "earlier", None),
        ("ek ghanta baad karo", "later", HOUR),
        ("रिया वाली कॉल 1 घंटा पहले कर दो", "earlier", HOUR),
        ("a bit later", "later", None),
    ],
)
def test_which_way(said, side, by):
    assert shift_said(said, PEOPLE) == Shift(side, by)


@pytest.mark.parametrize(
    "said",
    [
        "later",  # not now
        "make it later today",
        "Riya se lunch ke baad baat karni hai",
        "I will be late",
        "tell Riya I will come an hour later",
        "make it Monday",
        "remind me an hour earlier",
        "earlier you said Sunday, later Monday",
    ],
)
def test_anything_more_is_for_the_ai(said):
    assert shift_said(said, PEOPLE) is None


def at(hour, day=27):
    return datetime(2026, 12, day, hour, 0, tzinfo=INDIA)


def test_the_exact_time_comes_first_and_then_what_is_near():
    sunday = date(2026, 12, 27)
    assert shifted(Shift("later", HOUR), [at(17)], 20) == [
        When(on=sunday, at=time(18)),
        When(on=sunday, after=time(17, 20), before=time(20, 20)),
        When(on=sunday, after=time(17, 20)),
    ]
    assert shifted(Shift("earlier"), [at(17)], 20) == [
        When(on=sunday, after=time(14), before=time(17)),
        When(on=sunday, before=time(17)),
    ]
    # Before the first of several, and after the last.
    several = [at(11), at(17), at(19)]
    assert shifted(Shift("earlier", HOUR), several, 20)[0].before == time(11)
    assert shifted(Shift("later", HOUR), several, 20)[0].after == time(19, 20)
    # An hour after 11 at night is the next day.
    assert shifted(Shift("later", HOUR), [at(23)], 20)[0] == When(on=date(2026, 12, 28), at=time(0))


def test_the_same_time():
    assert says_same_time("same time on Monday") and says_same_time("उसी समय सोमवार को")
    assert not says_same_time("some time on Monday")
