"""Where nudges are kept: in memory, or in Postgres so a restart doesn't forget today's.

The app picks one at start (`use_store`); everything else asks `store()`.
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, time, timedelta
from typing import Protocol
from uuid import UUID

from psycopg import sql
from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.features.nudges.models import Nudge, NudgeState

COLUMNS = ("id", "owner_id", "person_id", "person_name", "reason", "state", "created_at", "asked")


class NudgeStore(Protocol):
    async def add(self, nudge: Nudge) -> None: ...

    async def get(self, nudge_id: UUID) -> Nudge | None: ...

    async def set_state(self, nudge_id: UUID, state: NudgeState) -> Nudge | None: ...

    async def for_owner(self, owner_id: UUID) -> list[Nudge]:
        """Newest first."""

    async def last_for(self, owner_id: UUID, person_id: UUID) -> datetime | None:
        """When this person was last suggested to this owner."""

    async def unasked_on_day(self, owner_id: UUID, now: datetime) -> int:
        """How many nudges the owner didn't ask for went out on `now`'s day, in `now`'s zone."""


def _day(now: datetime) -> tuple[datetime, datetime]:
    start = datetime.combine(now.date(), time(0), tzinfo=now.tzinfo)
    return start, datetime.combine(now.date() + timedelta(days=1), time(0), tzinfo=now.tzinfo)


class MemoryNudges:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self.rows: dict[UUID, Nudge] = {}

    async def add(self, nudge):
        self.rows.setdefault(nudge.id, nudge)

    async def get(self, nudge_id):
        return self.rows.get(nudge_id)

    async def set_state(self, nudge_id, state):
        if nudge_id not in self.rows:
            return None
        self.rows[nudge_id] = self.rows[nudge_id].model_copy(update={"state": state})
        return self.rows[nudge_id]

    async def for_owner(self, owner_id):
        mine = [n for n in self.rows.values() if n.owner_id == owner_id]
        return sorted(mine, key=lambda n: n.created_at, reverse=True)

    async def last_for(self, owner_id, person_id):
        times = [
            n.created_at for n in self.rows.values()
            if n.owner_id == owner_id and n.person_id == person_id
        ]
        return max(times, default=None)

    async def unasked_on_day(self, owner_id, now):
        start, end = _day(now)
        return sum(
            1 for n in self.rows.values()
            if n.owner_id == owner_id and not n.asked and start <= n.created_at < end
        )


class PostgresNudges:
    """Migrations 0021 and 0025. The server writes as itself; people may only read their own."""

    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def add(self, nudge):
        query = sql.SQL("insert into nudges ({}) values ({}) on conflict (id) do nothing").format(
            _names(), sql.SQL(", ").join(map(sql.Placeholder, COLUMNS))
        )
        values = nudge.model_dump() | {"state": nudge.state.value}
        async with self._pool.connection() as db:
            await db.execute(query, values)

    async def get(self, nudge_id):
        found = await self._all("select {} from nudges where id = %s", nudge_id)
        return found[0] if found else None

    async def set_state(self, nudge_id, state):
        found = await self._all(
            "update nudges set state = %s, updated_at = now() where id = %s returning {}",
            state.value,
            nudge_id,
        )
        return found[0] if found else None

    async def for_owner(self, owner_id):
        return await self._all(
            "select {} from nudges where owner_id = %s order by created_at desc", owner_id
        )

    async def last_for(self, owner_id, person_id):
        async with self._pool.connection() as db:
            cursor = await db.execute(
                "select max(created_at) from nudges where owner_id = %s and person_id = %s",
                (owner_id, person_id),
            )
            return (await cursor.fetchone())[0]

    async def unasked_on_day(self, owner_id, now):
        start, end = _day(now)
        async with self._pool.connection() as db:
            cursor = await db.execute(
                "select count(*) from nudges where owner_id = %s and not asked"
                " and created_at >= %s and created_at < %s",
                (owner_id, start, end),
            )
            return (await cursor.fetchone())[0]

    async def _all(self, query: str, *params) -> list[Nudge]:
        async with self._pool.connection() as db:
            cursor = db.cursor(row_factory=dict_row)
            await cursor.execute(sql.SQL(query).format(_names()), params)
            return [Nudge(**row) for row in await cursor.fetchall()]


def _names() -> sql.Composable:
    return sql.SQL(", ").join(map(sql.Identifier, COLUMNS))


_STORE: NudgeStore = MemoryNudges()
# Set only while the public demo is being served, which has a store of its own.
_INSTEAD: ContextVar[NudgeStore | None] = ContextVar("NudgeStore", default=None)


def store() -> NudgeStore:
    return _INSTEAD.get() or _STORE


def use_store(new: NudgeStore) -> None:
    global _STORE
    _STORE = new


@contextmanager
def instead(other: NudgeStore) -> Iterator[None]:
    """Use another store, for the code run in here and the tasks it starts."""
    before = _INSTEAD.set(other)
    try:
        yield
    finally:
        _INSTEAD.reset(before)
