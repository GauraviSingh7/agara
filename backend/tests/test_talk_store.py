"""When someone last talked to each person in their circle, in memory or in Postgres.

The Postgres runs need a test database, as in tests/conftest.py, and are skipped without one.
"""

from datetime import UTC, datetime, timedelta
from uuid import UUID

import psycopg
import pytest

from app.db.pool import make_pool
from app.features.calls.talks import MemoryTalks, PostgresTalks

OM, RIYA = UUID(int=1), UUID(int=2)
DADI, NANA = UUID(int=11), UUID(int=14)
MORNING = datetime(2026, 12, 26, 4, 0, tzinfo=UTC)


@pytest.fixture(params=["memory", "postgres"])
async def store(request):
    if request.param == "memory":
        yield MemoryTalks()
        return
    url = request.getfixturevalue("database_url")
    with psycopg.connect(url, autocommit=True) as db:
        db.execute("insert into auth.users values (%s), (%s)", (OM, RIYA))
    async with make_pool(url) as pool:
        yield PostgresTalks(pool)


async def test_nothing_until_they_have_talked(store):
    assert await store.last_talked(OM, DADI) is None


async def test_the_latest_talk_is_kept(store):
    await store.record(OM, DADI, MORNING)
    await store.record(OM, DADI, MORNING + timedelta(hours=5))

    assert await store.last_talked(OM, DADI) == MORNING + timedelta(hours=5)


async def test_an_older_talk_arriving_late_changes_nothing(store):
    await store.record(OM, DADI, MORNING + timedelta(hours=5))
    await store.record(OM, DADI, MORNING)

    assert await store.last_talked(OM, DADI) == MORNING + timedelta(hours=5)


async def test_each_person_and_each_owner_on_their_own(store):
    await store.record(OM, DADI, MORNING)

    assert await store.last_talked(OM, NANA) is None
    assert await store.last_talked(RIYA, DADI) is None
