"""Until when you are free, for the note after a call nobody answered."""

from datetime import UTC, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest

from app.features.calls import service
from app.features.calls.api import router as calls_router
from app.features.moments import queries
from app.features.moments.models import Moment, Window, expiry_of, without
from app.voice.context import NoCalendars, Profile

from .conftest import DADI, OM, TZ


def at(hour, minute=0, day=27):
    return datetime(2026, 12, day, hour, minute, tzinfo=TZ)


class Calendar:
    """A connected calendar, busy at the given times. It answers in UTC, as Google can."""

    def __init__(self, *busy, is_down=False):
        self.busy = list(busy)
        self.is_down = is_down

    async def events(self, user_id, span):
        if self.is_down:
            raise ConnectionError
        return []

    async def free(self, user_id, windows):
        utc = [Window(w.start.astimezone(UTC), w.end.astimezone(UTC)) for w in windows]
        return without(utc, self.busy)


@pytest.fixture
def quiet(context):
    def _quiet(hours, zone=TZ):
        context.directory.profiles = {OM: Profile("Om", "en-IN", time_zone=zone, quiet_hours=hours)}

    _quiet((time(22), time(8)))
    return _quiet


@pytest.fixture
def free(context, quiet):
    """What Om's note would say at `now`, with a connected calendar busy at these times."""

    async def _free(now, *busy):
        context.calendars = Calendar(*busy)
        return await service.free_until(context, OM, now)

    return _free


async def test_free_until_the_next_thing_in_the_calendar(free):
    assert await free(at(18), Window(at(21), at(22))) == at(21)


async def test_rounds_down_to_a_quarter_hour(free):
    assert await free(at(18), Window(at(21, 14), at(22))) == at(21)
    assert await free(at(18), Window(at(20, 59), at(22))) == at(20, 45)


async def test_quiet_hours_end_it(free, quiet):
    assert await free(at(18)) == at(22)
    # They start after midnight.
    quiet((time(1), time(8)))
    assert await free(at(22)) == at(1, day=28)


async def test_midnight_ends_it_without_quiet_hours(free, quiet):
    quiet(None)
    assert await free(at(18)) == at(0, day=28)


async def test_counts_in_their_own_time_zone(free, quiet):
    kathmandu = ZoneInfo("Asia/Kathmandu")
    quiet((time(21, 50), time(8)), kathmandu)
    assert await free(at(18)) == datetime(2026, 12, 27, 21, 45, tzinfo=kathmandu)


async def test_an_agreed_call_ends_it(context, free, monkeypatch):
    monkeypatch.setattr(queries, "now", lambda: at(18))
    moment = Moment(
        asker_id=OM,
        person_id=DADI.id,
        other_id=None,
        minutes=20,
        way="meet",
        windows=[Window(at(20), at(21))],
        options=[at(20)],
        expires_at=expiry_of([at(20)]),
    )
    await context.moments.add(moment)
    await context.moments.agree(moment.id, at(20))
    assert await free(at(18)) == at(20)


@pytest.mark.parametrize(
    "now, busy",
    [
        (at(18), [Window(at(17), at(19))]),  # busy now
        (at(18), [Window(at(18, 10), at(19))]),  # ten minutes left
        (at(20, 59), [Window(at(21, 14), at(22))]),  # only a minute once rounded
        (at(23), []),  # quiet hours, before midnight
        (at(7), []),  # and after it
    ],
)
async def test_no_time_when_there_is_little_or_none(free, now, busy):
    assert await free(now, *busy) is None


async def test_no_time_without_a_calendar(context, quiet):
    context.calendars = NoCalendars()
    assert await service.free_until(context, OM, at(18)) is None


async def test_no_time_when_the_calendar_cannot_be_reached(context, quiet):
    context.calendars = Calendar(is_down=True)
    assert await service.free_until(context, OM, at(18)) is None


def test_the_address_answers_for_the_signed_in_user(app, om, context):
    app.include_router(calls_router)
    context.calendars = Calendar()
    later = datetime.now(TZ) + timedelta(minutes=1)
    answer = om.get("/v1/calls/free-until")
    assert answer.status_code == 200
    # FakeDirectory's Om has no quiet hours, so it is midnight, unless that is moments away.
    end = answer.json()["free_until"]
    assert end is None or datetime.fromisoformat(end) > later


def test_nobody_is_told_without_signing_in(app, guest):
    app.include_router(calls_router)
    assert guest.get("/v1/calls/free-until").status_code == 422  # no x-user header
