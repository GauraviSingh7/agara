"""Who switched it on, the presses that are running, and the days they were used.

The days have no place in them. They stay after a press is stopped or has expired, as long as
they still limit something.

`press` is one step that nothing else of the same pair can come between: of two people pressing at
the same moment, exactly one finds the other's press, and a match happens once.
"""

from collections.abc import Callable
from dataclasses import replace
from datetime import date, datetime
from typing import Protocol
from uuid import UUID

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

from .models import Pair, Press
from .presses import WEEK, may_press

# Given the other's running press, if any: whether the two match.
Decide = Callable[[Press | None], bool]


class NearbyStore(Protocol):
    async def switch_on(self, owner_id: UUID, other_id: UUID) -> None: ...

    async def switch_off(self, owner_id: UUID, other_id: UUID) -> None:
        """The owner's press goes with it. The days used stay."""

    async def stop(self, owner_id: UUID, other_id: UUID) -> None:
        """Delete the owner's press and its place. The day stays used."""

    async def own(
        self, owner_id: UUID, other_id: UUID, today: date
    ) -> tuple[bool, Press | None, list[date]]:
        """The owner's side only: switched on, their press, and the days that still count."""

    async def press(
        self, owner_id: UUID, other_id: UUID, press: Press, today: date, decide: Decide
    ) -> bool:
        """Use one of the owner's presses and keep it, if they switched it on and their limits
        allow. True if that made a match, and then neither press keeps its place."""

    async def delete_expired(self, now: datetime, today: date) -> int:
        """Delete presses whose time is over, and days too old to count. Returns the presses."""


class MemoryNearby:
    """For tests, and for working without a database. Forgets everything on restart.

    Nothing in `press` waits, so nothing can come between its lines.
    """

    def __init__(self):
        self.on: set[tuple[UUID, UUID]] = set()
        self.presses: dict[tuple[UUID, UUID], Press] = {}
        self.days: set[tuple[UUID, UUID, date]] = set()

    async def switch_on(self, owner_id, other_id):
        self.on.add((owner_id, other_id))

    async def switch_off(self, owner_id, other_id):
        self.on.discard((owner_id, other_id))
        await self.stop(owner_id, other_id)

    async def stop(self, owner_id, other_id):
        self.presses.pop((owner_id, other_id), None)

    async def own(self, owner_id, other_id, today):
        mine = (owner_id, other_id)
        return mine in self.on, self.presses.get(mine), self._used(owner_id, other_id, today)

    async def press(self, owner_id, other_id, press, today, decide):
        mine, theirs = (owner_id, other_id), (other_id, owner_id)
        if mine not in self.on or not may_press(self._used(*mine, today), today):
            return False
        self.days.add((*mine, today))
        self.presses[mine] = press
        other = self.presses.get(theirs)
        if not (decide(other) and theirs in self.on):
            return False
        for key in (mine, theirs):
            self.presses[key] = replace(self.presses[key], area=None, cell=None)
        return True

    async def delete_expired(self, now, today):
        over = [key for key, press in self.presses.items() if press.until <= now]
        for key in over:
            del self.presses[key]
        self.days = {row for row in self.days if row[2] > today - WEEK}
        return len(over)

    def _used(self, owner_id, other_id, today) -> list[date]:
        return [d for o, t, d in self.days if (o, t) == (owner_id, other_id) and d > today - WEEK]


class PostgresNearby:
    """Only the server reads or writes these tables."""

    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def switch_on(self, owner_id, other_id):
        async with self._pool.connection() as db:
            await db.execute(
                "insert into nearby_consent (owner_id, other_id) values (%s, %s)"
                " on conflict do nothing",
                (owner_id, other_id),
            )

    async def switch_off(self, owner_id, other_id):
        async with self._pool.connection() as db, db.transaction():
            await self._take_turns(db, owner_id, other_id)
            await db.execute(
                "delete from nearby_consent where owner_id = %s and other_id = %s",
                (owner_id, other_id),
            )
            await self._delete_press(db, owner_id, other_id)

    async def stop(self, owner_id, other_id):
        async with self._pool.connection() as db, db.transaction():
            await self._take_turns(db, owner_id, other_id)
            await self._delete_press(db, owner_id, other_id)

    async def own(self, owner_id, other_id, today):
        async with self._pool.connection() as db:
            return (
                await self._is_on(db, owner_id, other_id),
                await self._press_of(db, owner_id, other_id),
                await self._used(db, owner_id, other_id, today),
            )

    async def press(self, owner_id, other_id, press, today, decide):
        async with self._pool.connection() as db, db.transaction():
            await self._take_turns(db, owner_id, other_id)
            if not await self._is_on(db, owner_id, other_id):
                return False
            if not may_press(await self._used(db, owner_id, other_id, today), today):
                return False
            await db.execute(
                "insert into nearby_press_days (owner_id, other_id, day) values (%s, %s, %s)",
                (owner_id, other_id, today),
            )
            await db.execute(
                "insert into nearby_presses (owner_id, other_id, area, cell, until)"
                " values (%s, %s, %s, %s, %s) on conflict (owner_id, other_id) do update"
                " set area = excluded.area, cell = excluded.cell, until = excluded.until",
                (owner_id, other_id, press.area, press.cell, press.until),
            )
            # Both are always read, so that every press takes as long.
            theirs = await self._press_of(db, other_id, owner_id)
            their_on = await self._is_on(db, other_id, owner_id)
            if not (decide(theirs) and their_on):
                return False
            await db.execute(
                "update nearby_presses set area = null, cell = null"
                " where (owner_id, other_id) in ((%s, %s), (%s, %s))",
                (owner_id, other_id, other_id, owner_id),
            )
            return True

    async def delete_expired(self, now, today):
        async with self._pool.connection() as db, db.transaction():
            deleted = await db.execute("delete from nearby_presses where until <= %s", (now,))
            await db.execute("delete from nearby_press_days where day <= %s", (today - WEEK,))
            return deleted.rowcount

    async def _take_turns(self, db: AsyncConnection, owner_id: UUID, other_id: UUID) -> None:
        """Held until the transaction ends, and the same from either side of the pair."""
        pair = Pair.of(owner_id, other_id)
        await db.execute(
            "select pg_advisory_xact_lock(hashtextextended(%s, 0))",
            (f"nearby:{pair.first}:{pair.second}",),
        )

    async def _is_on(self, db, owner_id, other_id) -> bool:
        cursor = await db.execute(
            "select 1 from nearby_consent where owner_id = %s and other_id = %s",
            (owner_id, other_id),
        )
        return await cursor.fetchone() is not None

    async def _press_of(self, db, owner_id, other_id) -> Press | None:
        cursor = await db.execute(
            "select until, area, cell from nearby_presses where owner_id = %s and other_id = %s",
            (owner_id, other_id),
        )
        row = await cursor.fetchone()
        return Press(*row) if row else None

    async def _used(self, db, owner_id, other_id, today) -> list[date]:
        cursor = await db.execute(
            "select day from nearby_press_days where owner_id = %s and other_id = %s and day > %s",
            (owner_id, other_id, today - WEEK),
        )
        return [day for (day,) in await cursor.fetchall()]

    async def _delete_press(self, db, owner_id, other_id) -> None:
        await db.execute(
            "delete from nearby_presses where owner_id = %s and other_id = %s",
            (owner_id, other_id),
        )
