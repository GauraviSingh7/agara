"""How many searches for places a person has started today.

Each search costs money, and one that finds nothing can be tried again, so there is a most.
"""

from datetime import date
from typing import Protocol
from uuid import UUID

from psycopg_pool import AsyncConnectionPool

# For one person in one day. A set of places for a pair has a most of its own.
MOST_SEARCHES = 6


class SearchCounts(Protocol):
    async def claim(self, user_id: UUID, day: date) -> bool:
        """Count one search. False if they have none left, and then nothing is counted."""

    async def has_left(self, user_id: UUID, day: date) -> bool: ...


class MemorySearches:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self.rows: dict[tuple[UUID, date], int] = {}

    async def claim(self, user_id, day):
        if not await self.has_left(user_id, day):
            return False
        self.rows[user_id, day] = self.rows.get((user_id, day), 0) + 1
        return True

    async def has_left(self, user_id, day):
        return self.rows.get((user_id, day), 0) < MOST_SEARCHES


class PostgresSearches:
    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def claim(self, user_id, day):
        # One statement, so two taps at the same moment cannot both take the last one.
        async with self._pool.connection() as db:
            counted = await db.execute(
                "insert into place_searches as used (user_id, day, searches) values (%s, %s, 1)"
                " on conflict (user_id, day) do update set searches = used.searches + 1"
                " where used.searches < %s",
                (user_id, day, MOST_SEARCHES),
            )
            return counted.rowcount == 1

    async def has_left(self, user_id, day):
        async with self._pool.connection() as db:
            cursor = await db.execute(
                "select searches from place_searches where user_id = %s and day = %s",
                (user_id, day),
            )
            row = await cursor.fetchone()
        return row is None or row[0] < MOST_SEARCHES
