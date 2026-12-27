"""The nudge store keeps what was suggested and when, in memory or in Postgres.

The Postgres runs need a test database, as in tests/conftest.py, and are skipped without one.
"""

from datetime import datetime, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import psycopg
import pytest

from app.db.pool import make_pool
from app.features.nudges.models import Nudge, NudgeState
from app.features.nudges.queries import MemoryNudges, PostgresNudges

IST = ZoneInfo("Asia/Kolkata")
LONDON = ZoneInfo("Europe/London")
OM, RIYA = UUID(int=1), UUID(int=2)
DADI, NANA = UUID(int=11), UUID(int=14)


def nudge(owner=OM, person=DADI, at=datetime(2026, 12, 26, 10, 0, tzinfo=IST), asked=False):
    return Nudge(
        owner_id=owner, person_id=person, person_name="Dadi", reason="a good moment to call",
        created_at=at, asked=asked,
    )


def _with_users(url: str) -> None:
    with psycopg.connect(url, autocommit=True) as db:
        db.execute("insert into auth.users values (%s), (%s)", (OM, RIYA))


@pytest.fixture(params=["memory", "postgres"])
async def store(request):
    if request.param == "memory":
        yield MemoryNudges()
        return
    url = request.getfixturevalue("database_url")
    _with_users(url)
    async with make_pool(url) as pool:
        yield PostgresNudges(pool)


async def test_what_is_added_comes_back(store):
    added = nudge(asked=True)
    await store.add(added)

    assert await store.get(added.id) == added
    assert await store.get(uuid4()) is None


async def test_a_second_copy_saving_the_same_nudge_keeps_the_first(store):
    """Two copies of the app ticking together save under one id; the first one stays."""
    first = nudge(person=DADI)
    await store.add(first)
    await store.add(first.model_copy(update={"person_id": NANA, "person_name": "Nana"}))

    assert await store.get(first.id) == first
    assert len(await store.for_owner(OM)) == 1


async def test_its_state_can_change(store):
    added = nudge()
    await store.add(added)

    changed = await store.set_state(added.id, NudgeState.acted)

    assert changed is not None and changed.state == NudgeState.acted
    assert (await store.get(added.id)).state == NudgeState.acted
    assert await store.set_state(uuid4(), NudgeState.acted) is None


async def test_each_person_sees_only_their_own_newest_first(store):
    older = nudge(at=datetime(2026, 12, 25, 10, 0, tzinfo=IST))
    newer = nudge(at=datetime(2026, 12, 26, 10, 0, tzinfo=IST))
    theirs = nudge(owner=RIYA)
    for n in (older, newer, theirs):
        await store.add(n)

    assert [n.id for n in await store.for_owner(OM)] == [newer.id, older.id]


async def test_when_someone_was_last_suggested(store):
    await store.add(nudge(at=datetime(2026, 12, 24, 10, 0, tzinfo=IST)))
    await store.add(nudge(at=datetime(2026, 12, 25, 18, 0, tzinfo=IST)))
    await store.add(nudge(person=NANA, at=datetime(2026, 12, 26, 9, 0, tzinfo=IST)))

    last = await store.last_for(OM, DADI)

    assert last == datetime(2026, 12, 25, 18, 0, tzinfo=IST)
    assert await store.last_for(RIYA, DADI) is None


async def test_only_unasked_ones_today_count(store):
    await store.add(nudge(at=datetime(2026, 12, 26, 9, 0, tzinfo=IST)))
    await store.add(nudge(at=datetime(2026, 12, 26, 9, 30, tzinfo=IST), asked=True))
    await store.add(nudge(at=datetime(2026, 12, 25, 9, 0, tzinfo=IST)))  # yesterday
    await store.add(nudge(owner=RIYA, at=datetime(2026, 12, 26, 9, 0, tzinfo=IST)))

    assert await store.unasked_on_day(OM, datetime(2026, 12, 26, 20, 0, tzinfo=IST)) == 1


async def test_today_is_on_the_clock_of_whoever_asks(store):
    # 23:30 on the 25th in India is 18:00 on the 25th in London.
    await store.add(nudge(at=datetime(2026, 12, 25, 23, 30, tzinfo=IST)))

    just_after_midnight_in_india = datetime(2026, 12, 26, 1, 0, tzinfo=IST)
    same_moment_in_london = just_after_midnight_in_india.astimezone(LONDON)  # 19:30 on the 25th

    assert same_moment_in_london.day == 25
    assert await store.unasked_on_day(OM, just_after_midnight_in_india) == 0
    assert await store.unasked_on_day(OM, same_moment_in_london) == 1


async def test_a_restart_keeps_the_day(database_url):
    """What the store is for: after the app restarts, today's nudge is still there."""
    _with_users(database_url)
    today = datetime(2026, 12, 26, 10, 0, tzinfo=IST)
    added = nudge(at=today)
    async with make_pool(database_url) as pool:
        await PostgresNudges(pool).add(added)

    async with make_pool(database_url) as pool:  # a new app, a new pool
        again = PostgresNudges(pool)
        assert await again.unasked_on_day(OM, today + timedelta(hours=2)) == 1
        assert await again.get(added.id) == added
