"""How often, in people's own words, and when it comes next."""

from datetime import date, datetime
from zoneinfo import ZoneInfo

import pytest

from app.agent.repeats import birthday_in, first_day_of, next_time, repeats_said, without_when

INDIA = ZoneInfo("Asia/Kolkata")


@pytest.mark.parametrize(
    ("said", "often"),
    [
        ("Remind me every day at 8 to take my medicine", "daily"),
        ("Har roz subah dawai", "daily"),
        ("रोज़ सुबह दवाई", "daily"),
        ("हर शाम पानी देना", "daily"),
        ("every weekday at 7", "weekdays"),
        ("every Sunday call Dadi", "weekly"),
        ("Riya se har Sunday baat", "weekly"),
        ("हर रविवार", "weekly"),
        ("हर संडे", "weekly"),
        ("har hafte", "weekly"),
        ("pay the rent every month", "monthly"),
        ("हर महीने किराया", "monthly"),
        ("har saal", "yearly"),
        # More than this can do, and they are told that it is only once.
        ("every other day", None),
        ("every Sunday and Wednesday", None),
        ("on Sunday", None),
        ("everyone is home today", None),
    ],
)
def test_how_often(said, often):
    assert repeats_said(said) == often


@pytest.mark.parametrize(
    ("start", "often", "after", "expected"),
    [
        ("2026-12-27 18:00", "daily", "2026-12-27 18:00", "2026-12-28 18:00"),
        # A server that was off for days doesn't catch up on each of them.
        ("2026-12-27 18:00", "daily", "2027-01-02 09:00", "2027-01-02 18:00"),
        ("2027-01-01 07:00", "weekdays", "2027-01-01 07:00", "2027-01-04 07:00"),  # a Friday
        ("2026-12-27 18:00", "weekly", "2026-12-27 18:00", "2027-01-03 18:00"),
        ("2027-01-31 09:00", "monthly", "2027-01-31 09:00", "2027-02-28 09:00"),
        ("2026-12-05 09:00", "monthly", "2026-12-05 09:00", "2027-01-05 09:00"),
        ("2028-02-29 09:00", "yearly", "2028-02-29 09:00", "2029-02-28 09:00"),
    ],
)
def test_the_next_one(start, often, after, expected):
    def at(text):
        return datetime.fromisoformat(text).replace(tzinfo=INDIA)

    assert next_time(at(start), often, INDIA, after=at(after)) == at(expected)


def test_the_hour_stays_when_the_clocks_change():
    london = ZoneInfo("Europe/London")
    before = datetime(2027, 3, 27, 9, 0, tzinfo=london)  # the clocks go forward that night
    coming = next_time(before.astimezone(INDIA), "daily", london, after=before)
    assert (coming.day, coming.hour) == (28, 9)


@pytest.mark.parametrize(
    ("said", "day"),
    [
        ("Dadi's birthday is on 5 January", date(2027, 1, 5)),
        ("Kabir's birthday is December 30th", date(2026, 12, 30)),
        ("मीरा का जन्मदिन 3 मार्च को है", date(2027, 3, 3)),
        ("Our anniversary is 1st of December", date(2027, 12, 1)),
        ("Meera's birthday is on 29 February", date(2027, 2, 28)),
        ("Meera's birthday is soon", None),
        ("The exam is on 5 January", None),
        ("Dadi's birthday is on 45 January", None),
    ],
)
def test_birthdays(said, day):
    assert birthday_in(said, date(2026, 12, 26)) == day


@pytest.mark.parametrize(
    ("said", "day"),
    [
        ("हर महीने की 1 तारीख को किराया देना", date(2027, 1, 1)),
        ("every month on the 28th", date(2026, 12, 28)),
        ("har mahine 31 tareekh ko", date(2026, 12, 31)),
        ("every month", None),
    ],
)
def test_the_day_of_every_month(said, day):
    assert first_day_of(said, repeats_said(said), date(2026, 12, 26)) == day


@pytest.mark.parametrize(
    ("what", "left"),
    [
        ("रोज़ शाम 6 बजे तुलसी में पानी देने", "तुलसी में पानी देने"),
        ("हर महीने की 1 तारीख को किराया देने", "किराया देने"),
        ("har Sunday subah Dadi ko phone karne", "Dadi ko phone karne"),
        ("take my medicine", "take my medicine"),
        ("every morning", "every morning"),
        ("call Dadi every Sunday", "call Dadi every Sunday"),
    ],
)
def test_what_to_do_says_nothing_of_when(what, left):
    assert without_when(what) == left
