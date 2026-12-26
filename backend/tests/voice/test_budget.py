import asyncio
from datetime import date

import pytest

from app.db.pool import make_pool
from app.voice.budget import DailyLimit, Limits, MemorySpend, PostgresSpend, letters, spending_for

from ..conftest import DADI, OM, RIYA

DAY = date(2026, 12, 25)
ALL = Limits(everyone=100, each=100)
SHARED = Limits(everyone=100, each=40)


def test_spending_stops_at_the_limit_and_starts_again_the_next_day():
    async def go():
        store = MemorySpend()
        assert await store.add(DAY, 60, ALL) is True
        assert await store.add(DAY, 60, ALL) is False
        # What was refused is not counted, so a smaller call still fits.
        assert await store.add(DAY, 40, ALL) is True
        assert await store.add(date(2026, 12, 26), 60, ALL) is True

    asyncio.run(go())


def test_the_limit_is_in_rupees():
    limit = DailyLimit(MemorySpend(), rupees=1)
    assert asyncio.run(limit.allows(100)) is True
    assert asyncio.run(limit.allows(1)) is False


@pytest.mark.parametrize("count, paise", [(0, 1), (100, 20), (1000, 200)])
def test_letters_cost_what_the_price_list_says(count, paise):
    assert letters("a" * count) == paise


def test_many_calls_at_once_cannot_slip_past_the_limit(database_url):
    async def go():
        async with make_pool(database_url) as pool:
            store = PostgresSpend(pool)
            assert await store.add(DAY, 200, ALL) is False
            allowed = await asyncio.gather(*(store.add(DAY, 30, ALL) for _ in range(20)))
            assert sum(allowed) == 3

    asyncio.run(go())


async def one_person_cannot_use_up_everyones(store):
    assert await store.add(DAY, 40, SHARED, OM) is True
    assert await store.add(DAY, 1, SHARED, OM) is False
    # Riya can go on, and what Om was refused is not counted for anyone.
    assert await store.add(DAY, 40, SHARED, RIYA) is True
    assert await store.add(DAY, 21, SHARED) is False
    assert await store.add(DAY, 20, SHARED) is True
    # Everyone's is used up. That refusal must not count towards someone's own either.
    assert await store.add(DAY, 30, SHARED, DADI.id) is False
    assert await store.add(DAY, 30, Limits(everyone=200, each=40), DADI.id) is True


def test_one_person_cannot_use_up_everyones():
    asyncio.run(one_person_cannot_use_up_everyones(MemorySpend()))


def test_one_person_cannot_use_up_everyones_in_postgres(database_url):
    async def go():
        async with make_pool(database_url) as pool:
            async with pool.connection() as db:
                people = (OM, RIYA, DADI.id)
                await db.execute("insert into auth.users values (%s), (%s), (%s)", people)
            await one_person_cannot_use_up_everyones(PostgresSpend(pool))
            store = PostgresSpend(pool)
            day = date(2026, 12, 26)
            allowed = await asyncio.gather(*(store.add(day, 15, SHARED, OM) for _ in range(20)))
            assert sum(allowed) == 2

    asyncio.run(go())


def test_the_work_counts_for_whoever_it_is_done_for():
    async def go():
        store = MemorySpend()
        limit = DailyLimit(store, rupees=50, rupees_each=15)
        with spending_for(OM):
            # Two readings of one message run side by side.
            await asyncio.gather(limit.allows(100), limit.allows(100))
        await limit.allows(7)
        return {who: paise for (_, who), paise in store.days.items()}

    assert asyncio.run(go()) == {None: 207, OM: 200}
