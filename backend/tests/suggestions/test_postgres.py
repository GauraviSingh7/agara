"""The same stores on a real Postgres, and who may read them."""

import asyncio
import shutil
from dataclasses import replace
from uuid import uuid4

import psycopg
import pytest
from cryptography.fernet import Fernet

from app.db.migrate import MIGRATIONS, migrate
from app.db.pool import make_pool
from app.features.memories.sealed import Seal
from app.features.suggestions import service
from app.features.suggestions.searches import MOST_SEARCHES, PostgresSearches
from app.features.suggestions.store import PostgresSets
from app.features.suggestions.taste_store import NeedsUnreadable, PostgresTastes
from app.features.suggestions.tastes import Tastes
from app.features.thoughts.queries import as_user
from app.voice.errors import Refused

from ..places.made_up import TODAY
from .cases import gap
from .world import NINE, OM, RIYA, World


async def _world(pool, places=NINE):
    tastes = PostgresTastes(pool, Seal(None))
    for user in (OM, RIYA):
        await tastes.save(user, Tastes(home_area="Indiranagar", city="Bengaluru"))
    return World(PostgresSets(pool), tastes, places)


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
        home_area="इंदिरानगर",
        city="Bengaluru",
        paused={"market": TODAY},
        learned={"cafe": 72},
    )
    await store.save(OM, Tastes())
    await store.save(OM, mine)
    assert await store.get(OM) == mine
    async with pool.connection() as db:
        row = await (await db.execute("select s::text from suggestion_tastes s")).fetchone()
    assert "jain" not in row[0] and "Bengaluru" not in row[0]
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
    world = await _world(pool)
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
    world = await _world(pool, places)
    results = await asyncio.gather(*(world.make() for _ in range(6)), return_exceptions=True)
    assert sum(isinstance(r, Refused) for r in results) == 3
    request = uuid4()
    world.now = world.now.replace(year=2027, month=1, day=1)
    same = await asyncio.gather(
        *(world.make(request_id=request, windows=gap(days=4)) for _ in range(3))
    )
    assert len({view.id for view in same}) == 1


async def test_only_the_first_move_wins(pool):
    world = await _world(pool)
    sent = await world.sent()
    one = await world.sets.get(sent.id)
    assert not await world.sets.move(one, "made")
    assert await world.sets.move(one, "sent")


async def test_a_places_hours_come_back_as_they_were(pool):
    cafe, meal = NINE[0], NINE[3]
    week = (meal.hours[0], (), None, *meal.hours[3:])
    spare = [replace(cafe, hours=None), replace(meal, hours=week)]
    world = await _world(pool, spare)
    made = await world.make()
    kept = await world.sets.get(made.id)
    assert sorted(kept.places, key=lambda p: p.id) == sorted(spare, key=lambda p: p.id)


async def test_searches_are_counted_and_only_up_to_the_most(pool):
    store = PostgresSearches(pool)
    claimed = await asyncio.gather(*(store.claim(OM, TODAY) for _ in range(MOST_SEARCHES + 3)))
    assert sum(claimed) == MOST_SEARCHES
    assert not await store.has_left(OM, TODAY) and await store.has_left(RIYA, TODAY)
    async with as_user(pool, OM) as db:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            await db.execute("select * from place_searches")


async def test_rows_from_before_places_were_searched_for_still_load(empty_database_url, tmp_path):
    for path in sorted(MIGRATIONS.glob("*.sql")):
        if path.name < "0050":
            shutil.copy(path, tmp_path)
    migrate(empty_database_url, tmp_path)
    with psycopg.connect(empty_database_url) as db:
        db.execute("insert into auth.users (id) values (%s), (%s)", (OM, RIYA))
        db.execute(
            "insert into suggestion_tastes (user_id, sealed_needs, favourites, price_ceiling,"
            " areas, paused, learned, said) values (%s, 'plain:[\"veg\"]', '{cafe}', 2,"
            " '{indiranagar}', '{}', '{}', true)",
            (OM,),
        )
        db.execute(
            "insert into suggestion_sets (id, asker_id, person_id, other_id, cards, windows,"
            " expires_at, removed, engine, language, state, times)"
            " values (%s, %s, %s, %s, '[]', '[]', now(), 0, '1', 'en-IN', 'made', '[]')",
            (OM, OM, OM, RIYA),
        )
    migrate(empty_database_url)
    async with make_pool(empty_database_url) as pool:
        tastes = await PostgresTastes(pool, Seal(None)).get(OM)
        assert tastes == Tastes(
            favourites=("cafe",), needs=frozenset({"veg"}), price_ceiling=2, said=True
        )
        assert (await PostgresSets(pool).get(OM)).places == ()
