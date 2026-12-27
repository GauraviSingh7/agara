"""Two linked people, a clock that stands still, and both stores."""

from datetime import datetime, timedelta
from uuid import UUID

import h3
import psycopg
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db.pool import make_pool
from app.features.nearby import api
from app.features.nearby.service import Nearby
from app.features.nearby.store import MemoryNearby, PostgresNearby
from app.voice.context import INDIA, Person, signed_in_user
from app.voice.errors import install_errors

from ..conftest import user_from_header

OM, RIYA, STRANGER = UUID(int=1), UUID(int=2), UUID(int=3)
# How each is known in the other's circle.
RIYA_TO_OM, OM_TO_RIYA = UUID(int=11), UUID(int=12)
# In Om's circle, without the app.
DADI = UUID(int=13)

# A Sunday evening in India.
SIX = datetime(2026, 12, 27, 18, 0, tzinfo=INDIA)
HERE = h3.latlng_to_cell(12.9716, 77.5946, 7)
NEAR = sorted(h3.grid_ring(HERE, 2))[0]
FAR = sorted(h3.grid_ring(HERE, 3))[0]


class Circles:
    def __init__(self):
        self.circles = {
            OM: [Person(RIYA_TO_OM, "Riya", "en-IN", user_id=RIYA), Person(DADI, "Dadi", "hi-IN")],
            RIYA: [Person(OM_TO_RIYA, "Om", "en-IN", user_id=OM)],
        }

    async def person(self, owner_id, person_id):
        return next((p for p in self.circles.get(owner_id, []) if p.id == person_id), None)

    async def people(self, owner_id):
        return self.circles.get(owner_id, [])


class Clock:
    def __init__(self):
        self.time = SIX

    def __call__(self):
        return self.time

    def pass_(self, **how_long):
        self.time += timedelta(**how_long)


class Both:
    """The app's addresses as each of the two, and what was told."""

    def __init__(self, client: TestClient, nearby: Nearby, clock: Clock):
        self.client, self.nearby, self.clock = client, nearby, clock
        self.told = []
        nearby.on_match.append(self._tell)

    async def _tell(self, pair):
        self.told.append(pair)

    def ask(self, method, user, path="", **body):
        person = {OM: RIYA_TO_OM, RIYA: OM_TO_RIYA}[user]
        return self.client.request(
            method,
            f"/v1/nearby/{person}{path}",
            json=body or None,
            headers={"x-user": str(user.int)},
        )

    def on(self, *users):
        for user in users or (OM, RIYA):
            assert self.ask("PUT", user, adult=True).status_code == 200

    def press(self, user, cell=None, area=None, **later):
        place = {"area": area} if area else {"cell": cell or HERE}
        until = self.clock.time + timedelta(**(later or {"hours": 1}))
        return self.ask("POST", user, "/press", until=until.isoformat(), **place)

    def stop(self, user):
        assert self.ask("DELETE", user, "/press").status_code == 204

    def off(self, user):
        assert self.ask("DELETE", user).status_code == 204

    def state(self, user):
        return self.ask("GET", user).json()


def make_app(nearby: Nearby) -> FastAPI:
    app = FastAPI()
    install_errors(app)
    app.dependency_overrides[signed_in_user] = user_from_header
    api.install(app, nearby)
    return app


@pytest.fixture(params=["memory", "postgres"])
def both(request):
    clock, pool = Clock(), None
    if request.param == "postgres":
        url = request.getfixturevalue("database_url")
        with psycopg.connect(url, autocommit=True) as db:
            for user in (OM, RIYA, STRANGER):
                db.execute("insert into auth.users values (%s)", (user,))
        pool = make_pool(url)
    store = PostgresNearby(pool) if pool else MemoryNearby()
    nearby = Nearby(store, Circles(), clock=clock)
    with TestClient(make_app(nearby)) as client:
        if pool:
            client.portal.call(pool.open)
        yield Both(client, nearby, clock)
        if pool:
            client.portal.call(pool.close)
