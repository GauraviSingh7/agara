"""A short offer to talk stays private until both people make it."""

from datetime import UTC, datetime, time, timedelta
from uuid import UUID

import psycopg
import pytest

from app.db.pool import make_pool
from app.features.home.api import router
from app.features.home.offers import Offer, PostgresOffers
from app.features.moments.models import Window, without
from app.features.thoughts.queries import as_user
from app.voice.context import Person, Profile

from .conftest import DADI, OM, RIYA, TZ

PATH = "/v1/home/free-now"
TO_RIYA = f"{PATH}/{UUID(int=13)}"
TO_OM = f"{PATH}/{UUID(int=21)}"


@pytest.fixture(autouse=True)
def linked(app, context):
    app.include_router(router)
    context.directory.circles = {
        OM: [DADI, Person(UUID(int=13), "Riya", "en-IN", user_id=RIYA)],
        RIYA: [Person(UUID(int=21), "Om", "en-IN", user_id=OM)],
    }


def test_only_a_mutual_offer_is_visible_and_either_can_stop(om, riya):
    assert om.put(TO_RIYA).status_code == 204
    assert riya.get(PATH).json() == []
    [mine] = om.get(PATH).json()
    assert set(mine) == {"person_id", "until", "together_until"}
    assert mine["person_id"] == str(UUID(int=13)) and mine["together_until"] is None
    assert riya.put(TO_OM).status_code == 204
    for client in (om, riya):
        assert client.get(PATH).json()[0]["together_until"] == mine["until"]
    assert riya.delete(TO_OM).status_code == 204
    assert om.get(PATH).json() == [mine]
    assert riya.get(PATH).json() == []


def test_a_contact_is_not_a_link_and_a_link_must_still_go_both_ways(context, om, riya):
    assert om.put(f"{PATH}/{DADI.id}").status_code == 422
    assert riya.put(TO_RIYA).status_code == 404
    assert om.put(TO_RIYA).status_code == 204
    assert riya.put(TO_OM).status_code == 204
    context.directory.circles[RIYA] = []
    assert om.get(PATH).json() == []
    assert om.put(TO_RIYA).status_code == 422
    assert om.delete(TO_RIYA).status_code == 204


def test_offers_expire_and_respect_each_persons_quiet_hours(context, om, riya, monkeypatch):
    now = datetime(2026, 12, 28, 21, 50, tzinfo=TZ).astimezone(UTC)
    monkeypatch.setattr("app.features.home.free_now.now", lambda: now)
    context.directory.profiles = {
        OM: Profile("Om", "en-IN", quiet_hours=(time(22), time(8))),
        RIYA: Profile("Riya", "en-IN"),
    }
    assert om.put(TO_RIYA).status_code == riya.put(TO_OM).status_code == 204
    [theirs] = riya.get(PATH).json()
    assert datetime.fromisoformat(theirs["until"]) == now + timedelta(minutes=30)
    assert datetime.fromisoformat(theirs["together_until"]) == now + timedelta(minutes=10)
    now += timedelta(minutes=10)
    assert om.get(PATH).json() == []
    assert om.put(TO_RIYA).status_code == 422
    assert riya.get(PATH).json()[0]["together_until"] is None
    now += timedelta(minutes=20)
    assert riya.get(PATH).json() == []


def test_a_new_calendar_event_hides_a_match(context, om, riya):
    class Busy:
        async def free(self, user_id, windows):
            if user_id == OM:
                return without(windows, [Window(windows[0].start, windows[0].end)])
            return windows

    assert om.put(TO_RIYA).status_code == riya.put(TO_OM).status_code == 204
    context.calendars = Busy()
    assert riya.get(PATH).json()[0]["together_until"] is None
    assert om.put(TO_RIYA).status_code == 422


def test_a_calendar_failure_does_not_reveal_a_match(context, om, riya):
    class Down:
        async def free(self, user_id, windows):
            raise ConnectionError

    assert om.put(TO_RIYA).status_code == riya.put(TO_OM).status_code == 204
    context.calendars = Down()
    assert riya.get(PATH).json()[0]["together_until"] is None
    assert om.delete(TO_RIYA).status_code == 204
    assert om.put(TO_RIYA).status_code == 422


async def test_offers_in_postgres_are_private_and_retries_do_not_extend_them(database_url):
    start = datetime(2026, 12, 28, 10, tzinfo=UTC)
    end = start + timedelta(minutes=30)
    later = end + timedelta(minutes=5)
    async with make_pool(database_url) as pool:
        async with pool.connection() as db:
            await db.execute("insert into auth.users values (%s), (%s)", (OM, RIYA))
        store = PostgresOffers(pool)
        await store.share(OM, RIYA, start, end)
        await store.share(OM, RIYA, start, later)
        assert await store.mine(RIYA, start) == {}
        await store.share(RIYA, OM, start, later)
        assert await store.mine(OM, start) == {RIYA: Offer(end, later)}
        assert await store.mine(RIYA, end) == {OM: Offer(later, None)}
        assert await store.mine(OM, end) == {}
        await store.stop(RIYA, OM)
        assert await store.mine(OM, start) == {RIYA: Offer(end, None)}
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            async with as_user(pool, OM) as db:
                await db.execute("select * from free_now")
