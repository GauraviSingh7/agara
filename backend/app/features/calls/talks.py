"""When someone last talked to each person in their circle. Set by "Yes" to "Did you two talk?",
and read when choosing who to suggest next.

The app picks a store at start (`use_store`); everything else asks `store()`.
"""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime
from typing import Protocol
from uuid import UUID

from psycopg_pool import AsyncConnectionPool


class TalkStore(Protocol):
    async def record(self, owner_id: UUID, person_id: UUID, at: datetime) -> None:
        """An older talk never replaces a newer one."""

    async def last_talked(self, owner_id: UUID, person_id: UUID) -> datetime | None: ...


class MemoryTalks:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self.rows: dict[tuple[UUID, UUID], datetime] = {}

    async def record(self, owner_id, person_id, at):
        key = (owner_id, person_id)
        self.rows[key] = max(at, self.rows.get(key, at))

    async def last_talked(self, owner_id, person_id):
        return self.rows.get((owner_id, person_id))


class PostgresTalks:
    """Migration 0026. The server writes as itself; people may only read their own."""

    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def record(self, owner_id, person_id, at):
        async with self._pool.connection() as db:
            await db.execute(
                "insert into talks (owner_id, person_id, last_talked_at) values (%s, %s, %s)"
                " on conflict (owner_id, person_id) do update"
                " set last_talked_at = greatest(talks.last_talked_at, excluded.last_talked_at)",
                (owner_id, person_id, at),
            )

    async def last_talked(self, owner_id, person_id):
        async with self._pool.connection() as db:
            cursor = await db.execute(
                "select last_talked_at from talks where owner_id = %s and person_id = %s",
                (owner_id, person_id),
            )
            row = await cursor.fetchone()
            return row[0] if row else None


_STORE: TalkStore = MemoryTalks()
# Set only while the public demo is being served, which has a store of its own.
_INSTEAD: ContextVar[TalkStore | None] = ContextVar("TalkStore", default=None)


def store() -> TalkStore:
    return _INSTEAD.get() or _STORE


def use_store(new: TalkStore) -> None:
    global _STORE
    _STORE = new


@contextmanager
def instead(other: TalkStore) -> Iterator[None]:
    """Use another store, for the code run in here and the tasks it starts."""
    before = _INSTEAD.set(other)
    try:
        yield
    finally:
        _INSTEAD.reset(before)
