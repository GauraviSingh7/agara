"""The same stores on a real Postgres, and who may read them."""

import asyncio
from dataclasses import replace
from uuid import uuid4

import psycopg
import pytest
from cryptography.fernet import Fernet

from app.db.pool import make_pool
from app.features.memories.sealed import Seal
from app.features.suggestions import service
from app.features.suggestions.store import PostgresSets
from app.features.suggestions.taste_store import NeedsUnreadable, PostgresTastes
from app.features.suggestions.tastes import Tastes
from app.features.thoughts.queries import as_user
from app.voice.errors import Refused

from ..places.made_up import TODAY
from .cases import gap
from .world import NINE, OM, RIYA, World


@pytest.fixture
async def pool(database_url):
    with psycopg.connect(database_url) as db:
        for user in (OM, RIYA):
            db.execute("insert into auth.users (id) values (%s)", (user,))
    async with make_pool(database_url) as pool:
        yield pool


async def test_tastes_are_kept_with_needs_sealed(pool):
    store = PostgresTastes(pool, Seal(Fernet.generate_key().decode()))
    assert await store.get(OM) == Tastes()
    mine = Tastes(
        favourites=("cafe", "meal"),
        crossed="film",
        needs=frozenset({"jain"}),
        price_ceiling=2,
        areas=frozenset({"MG Road"}),
        paused={"market": TODAY},
        learned={"cafe": 72},
    )
    await store.save(OM, Tastes())
    await store.save(OM, mine)
    assert await store.get(OM) == mine
    async with pool.connection() as db:
        row = await (await db.execute("select s::text from suggestion_tastes s")).fetchone()
    assert "jain" not in row[0]
    with pytest.raises(NeedsUnreadable):
        await PostgresTastes(pool, Seal(Fernet.generate_key().decode())).get(OM)


async def test_nobody_reads_another_persons_tastes_or_any_set(pool):
    await PostgresTastes(pool, Seal(None)).save(OM, Tastes(favourites=("cafe",)))
    async with as_user(pool, RIYA) as db:
        assert await (await db.execute("select * from suggestion_tastes")).fetchall() == []
    for statement in ("select * from suggestion_sets", "delete from suggestion_tastes"):
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            async with as_user(pool, OM) as db:
                await db.execute(statement)


async def test_a_set_goes_all_the_way_and_reads_back_the_same(pool):
    world = World(PostgresSets(pool), PostgresTastes(pool, Seal(None)))
    made = await world.make()
    assert await world.see(made.id, OM) == made
    sent = await world.send(made.id, made.cards[0].place_id)
    assert await world.see(made.id, OM) == sent
    theirs = await world.see(made.id, RIYA)
    picked = await world.pick(theirs)
    assert await world.pick(theirs) == picked
    await service.record_happened(world.sets, OM, made.id, True)
    kept = await world.sets.get(made.id)
    assert (kept.answer, kept.happened, kept.chosen_start) == ("yes", True, picked.start)
    assert kept.removed == 0 and kept.moment_id == sent.moment_id


async def test_the_daily_limit_holds_when_taps_arrive_together(pool):
    # Spare places, as taps that don't quite arrive together each use up three.
    places = [*NINE, *(replace(p, id=f"spare-{p.id}") for p in NINE)]
    world = World(PostgresSets(pool), PostgresTastes(pool, Seal(None)), places)
    results = await asyncio.gather(*(world.make() for _ in range(6)), return_exceptions=True)
    assert sum(isinstance(r, Refused) for r in results) == 3
    request = uuid4()
    world.now = world.now.replace(year=2027, month=1, day=1)
    same = await asyncio.gather(
        *(world.make(request_id=request, windows=gap(days=4)) for _ in range(3))
    )
    assert len({view.id for view in same}) == 1


async def test_only_the_first_move_wins(pool):
    world = World(PostgresSets(pool), PostgresTastes(pool, Seal(None)))
    sent = await world.sent()
    one = await world.sets.get(sent.id)
    assert not await world.sets.move(one, "made")
    assert await world.sets.move(one, "sent")
