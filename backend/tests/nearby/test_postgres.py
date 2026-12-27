"""What only a real database can show: two presses at once, and who may read the tables."""

import asyncio
from datetime import timedelta
from uuid import uuid4

import psycopg

from app.db.pool import make_pool
from app.features.nearby import service
from app.features.nearby.models import PressRequest
from app.features.nearby.store import PostgresNearby
from app.features.thoughts.queries import as_user

from .conftest import HERE, OM, OM_TO_RIYA, RIYA, RIYA_TO_OM, SIX, Circles, Clock

TABLES = ("nearby_consent", "nearby_presses", "nearby_press_days")


async def test_two_presses_at_the_same_moment_make_one_match(database_url):
    pairs = 40
    circles = Circles()
    clock = Clock()
    with psycopg.connect(database_url, autocommit=True) as db:
        for user in (OM, RIYA):
            db.execute("insert into auth.users values (%s)", (user,))
    told = []

    async def tell(pair):
        told.append(pair)

    async with make_pool(database_url) as pool:
        nearby = service.Nearby(PostgresNearby(pool), circles, [tell], clock)
        await service.switch_on(nearby, OM, RIYA_TO_OM)
        await service.switch_on(nearby, RIYA, OM_TO_RIYA)
        for _ in range(pairs):
            press = PressRequest(cell=HERE, until=clock.time + timedelta(hours=1))
            answers = await asyncio.gather(
                service.press(nearby, OM, RIYA_TO_OM, press),
                service.press(nearby, RIYA, OM_TO_RIYA, press),
            )
            assert sorted(answer.matched for answer in answers) == [False, True]
            clock.pass_(days=8)
    assert len(told) == pairs


async def test_one_person_pressing_many_times_at_once_uses_one(database_url):
    with psycopg.connect(database_url, autocommit=True) as db:
        for user in (OM, RIYA):
            db.execute("insert into auth.users values (%s)", (user,))
    async with make_pool(database_url) as pool:
        nearby = service.Nearby(PostgresNearby(pool), Circles(), clock=Clock())
        await service.switch_on(nearby, OM, RIYA_TO_OM)
        press = PressRequest(cell=HERE, until=SIX + timedelta(hours=1))
        await asyncio.gather(*(service.press(nearby, OM, RIYA_TO_OM, press) for _ in range(8)))
    with psycopg.connect(database_url) as db:
        assert db.execute("select count(*) from nearby_press_days").fetchone() == (1,)


async def test_no_signed_in_user_can_read_or_write_the_tables(database_url):
    user = uuid4()
    async with make_pool(database_url) as pool:
        for table in TABLES:
            for query in (f"select * from {table}", f"delete from {table}"):
                try:
                    async with as_user(pool, user) as db:
                        await db.execute(query)
                except psycopg.errors.InsufficientPrivilege:
                    continue
                raise AssertionError(f"{query} was allowed")
