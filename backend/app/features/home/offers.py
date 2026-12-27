"""Only the two account IDs and an expiry. A retry never extends an offer."""

from dataclasses import dataclass
from datetime import datetime
from typing import Protocol
from uuid import UUID

from psycopg_pool import AsyncConnectionPool


@dataclass(frozen=True)
class Offer:
    until: datetime
    back_until: datetime | None


class Offers(Protocol):
    async def share(self, me: UUID, other: UUID, start: datetime, until: datetime) -> None: ...

    async def stop(self, me: UUID, other: UUID) -> None: ...

    async def mine(self, me: UUID, start: datetime) -> dict[UUID, Offer]: ...


class MemoryOffers:
    def __init__(self):
        self.rows: dict[tuple[UUID, UUID], datetime] = {}

    async def share(self, me, other, start, until):
        self.rows = {pair: end for pair, end in self.rows.items() if end > start}
        self.rows.setdefault((me, other), until)

    async def stop(self, me, other):
        self.rows.pop((me, other), None)

    async def mine(self, me, start):
        found = {}
        for (owner, other), end in self.rows.items():
            if owner == me and end > start:
                back = self.rows.get((other, me))
                found[other] = Offer(end, back if back and back > start else None)
        return found


class PostgresOffers:
    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def share(self, me, other, start, until):
        async with self._pool.connection() as db:
            await db.execute("delete from free_now where until <= %s", (start,))
            await db.execute(
                "insert into free_now (owner_id, other_id, until) values (%s, %s, %s)"
                " on conflict do nothing",
                (me, other, until),
            )

    async def stop(self, me, other):
        async with self._pool.connection() as db:
            await db.execute(
                "delete from free_now where owner_id = %s and other_id = %s", (me, other)
            )

    async def mine(self, me, start):
        async with self._pool.connection() as db:
            rows = await db.execute(
                "select m.other_id, m.until, b.until from free_now m"
                " left join free_now b on b.owner_id = m.other_id and b.other_id = m.owner_id"
                " and b.until > %s where m.owner_id = %s and m.until > %s",
                (start, me, start),
            )
            return {other: Offer(end, back) for other, end, back in await rows.fetchall()}
