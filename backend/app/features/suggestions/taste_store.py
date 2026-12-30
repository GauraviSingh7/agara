"""Where tastes are kept. Only ever read for working out that person's own suggestions."""

import json
import logging
from datetime import date
from typing import Protocol
from uuid import UUID

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

from app.features.memories.sealed import Seal
from app.features.thoughts.queries import as_user

from .tastes import Tastes

log = logging.getLogger("agara.suggestions")


class NeedsUnreadable(Exception):
    """Their needs or home can't be opened. Guessing "no needs" could send them somewhere they
    can't go."""


class TasteStore(Protocol):
    async def get(self, user_id: UUID) -> Tastes:
        """Empty tastes for someone who has said nothing."""

    async def save(self, user_id: UUID, tastes: Tastes) -> None: ...


class MemoryTastes:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self.rows: dict[UUID, Tastes] = {}

    async def get(self, user_id):
        return self.rows.get(user_id, Tastes())

    async def save(self, user_id, tastes):
        self.rows[user_id] = tastes


class PostgresTastes:
    def __init__(self, pool: AsyncConnectionPool, seal: Seal):
        self._pool, self._seal = pool, seal

    async def get(self, user_id):
        async with as_user(self._pool, user_id) as db:
            cursor = db.cursor(row_factory=dict_row)
            await cursor.execute("select * from suggestion_tastes where user_id = %s", (user_id,))
            row = await cursor.fetchone()
        if row is None:
            return Tastes()
        needs = self._seal.open(row["sealed_needs"])
        if needs is None:
            log.error("needs were sealed with another ENCRYPTION_KEY")
            raise NeedsUnreadable
        # Empty for a row from before there was a home to keep.
        home_area, city = None, None
        if row["sealed_home"]:
            home = self._seal.open(row["sealed_home"])
            if home is None:
                log.error("a home was sealed with another ENCRYPTION_KEY")
                raise NeedsUnreadable
            home_area, city = json.loads(home)
        return Tastes(
            favourites=tuple(row["favourites"]),
            crossed=row["crossed"],
            needs=frozenset(json.loads(needs)),
            price_ceiling=row["price_ceiling"],
            home_area=home_area,
            city=city,
            paused={kind: date.fromisoformat(day) for kind, day in row["paused"].items()},
            learned=row["learned"],
            said=row["said"],
        )

    async def save(self, user_id, tastes):
        # Sealed even when empty, so that a copy of the database doesn't show who has a need.
        needs = self._seal.close(json.dumps(sorted(tastes.needs)))
        home = self._seal.close(json.dumps([tastes.home_area, tastes.city], ensure_ascii=False))
        paused = {kind: day.isoformat() for kind, day in tastes.paused.items()}
        async with self._pool.connection() as db:
            await db.execute(
                "insert into suggestion_tastes (user_id, sealed_needs, favourites, crossed,"
                " price_ceiling, sealed_home, paused, learned, said)"
                " values (%s, %s, %s, %s, %s, %s, %s, %s, %s)"
                " on conflict (user_id) do update set sealed_needs = excluded.sealed_needs,"
                " favourites = excluded.favourites, crossed = excluded.crossed,"
                " price_ceiling = excluded.price_ceiling, sealed_home = excluded.sealed_home,"
                " paused = excluded.paused, learned = excluded.learned, said = excluded.said,"
                " updated_at = now()",
                (
                    user_id,
                    needs,
                    list(tastes.favourites),
                    tastes.crossed,
                    tastes.price_ceiling,
                    home,
                    Jsonb(paused),
                    Jsonb(dict(tastes.learned)),
                    tastes.said,
                ),
            )
