"""Which calls come back every week."""

from dataclasses import dataclass, fields, replace
from datetime import datetime
from typing import Protocol
from uuid import UUID

from psycopg.rows import class_row
from psycopg_pool import AsyncConnectionPool

from .models import Way


@dataclass(frozen=True)
class WeeklyCall:
    owner_id: UUID
    person_id: UUID
    minutes: int
    way: Way
    # The first request. The time agreed there is the time of every week.
    moment_id: UUID
    # The last week that was asked for. None until the first one is over.
    asked_for: datetime | None = None


class WeeklyStore(Protocol):
    async def save(self, weekly: WeeklyCall) -> None:
        """One for each person. A new one takes the place of the last."""

    async def get(self, owner_id: UUID, person_id: UUID) -> WeeklyCall | None: ...

    async def everyone(self) -> list[WeeklyCall]:
        """For everyone at once. Only for the server's own rounds."""

    async def set_asked_for(self, weekly: WeeklyCall, start: datetime) -> bool:
        """False if it was stopped, or asked for meanwhile."""

    async def delete(self, owner_id: UUID, person_id: UUID) -> None: ...


class MemoryWeekly:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self.rows: dict[tuple[UUID, UUID], WeeklyCall] = {}

    async def save(self, weekly):
        self.rows[weekly.owner_id, weekly.person_id] = weekly

    async def get(self, owner_id, person_id):
        return self.rows.get((owner_id, person_id))

    async def everyone(self):
        return list(self.rows.values())

    async def set_asked_for(self, weekly, start):
        if self.rows.get((weekly.owner_id, weekly.person_id)) != weekly:
            return False
        await self.save(replace(weekly, asked_for=start))
        return True

    async def delete(self, owner_id, person_id):
        self.rows.pop((owner_id, person_id), None)


_COLUMNS = ", ".join(field.name for field in fields(WeeklyCall))


class PostgresWeekly:
    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def save(self, weekly):
        async with self._pool.connection() as db:
            await db.execute(
                f"insert into weekly_calls ({_COLUMNS}) values (%s, %s, %s, %s, %s, %s)"
                " on conflict (owner_id, person_id) do update set minutes = excluded.minutes,"
                " way = excluded.way, moment_id = excluded.moment_id, asked_for = null",
                tuple(getattr(weekly, field.name) for field in fields(WeeklyCall)),
            )

    async def get(self, owner_id, person_id):
        found = await self._read("where owner_id = %s and person_id = %s", owner_id, person_id)
        return found[0] if found else None

    async def everyone(self):
        return await self._read("order by created_at")

    async def set_asked_for(self, weekly, start):
        async with self._pool.connection() as db:
            changed = await db.execute(
                "update weekly_calls set asked_for = %s where owner_id = %s and person_id = %s"
                " and moment_id = %s and asked_for is not distinct from %s",
                (start, weekly.owner_id, weekly.person_id, weekly.moment_id, weekly.asked_for),
            )
            return changed.rowcount == 1

    async def delete(self, owner_id, person_id):
        async with self._pool.connection() as db:
            await db.execute(
                "delete from weekly_calls where owner_id = %s and person_id = %s",
                (owner_id, person_id),
            )

    async def _read(self, where: str, *values) -> list[WeeklyCall]:
        # Read by the server, as the other person's card shows that it is every week too.
        async with self._pool.connection() as db:
            cursor = db.cursor(row_factory=class_row(WeeklyCall))
            await cursor.execute(f"select {_COLUMNS} from weekly_calls {where}", values)
            return await cursor.fetchall()
