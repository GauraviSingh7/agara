"""Where memories are kept. Only ever read for the person who said them."""

import json
import logging
from typing import Protocol
from uuid import UUID

from psycopg.rows import dict_row
from psycopg_pool import AsyncConnectionPool

from app.features.thoughts.queries import as_user

from .models import Fact
from .sealed import Seal

log = logging.getLogger("agara.memories")

# The plan expects a few hundred for each person, so one query can fetch them all.
MOST_READ = 300
_SEALED = {"kind", "words", "when"}


class MemoryStore(Protocol):
    async def save(self, fact: Fact, replaces: list[UUID]) -> None:
        """Keep it, in place of the ones it replaces. Saving it again changes nothing."""

    async def get(self, owner_id: UUID, fact_id: UUID) -> Fact | None: ...

    async def about(self, owner_id: UUID, person_id: UUID | None = None) -> list[Fact]:
        """What this owner said about a person, or about everyone. Oldest first."""

    async def delete(self, owner_id: UUID, fact_id: UUID) -> None: ...


class MemoriesInMemory:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self.rows: dict[UUID, Fact] = {}

    async def save(self, fact, replaces):
        for old in replaces:
            await self.delete(fact.owner_id, old)
        self.rows.setdefault(fact.id, fact)

    async def get(self, owner_id, fact_id):
        row = self.rows.get(fact_id)
        return row if row and row.owner_id == owner_id else None

    async def about(self, owner_id, person_id=None):
        return [
            row
            for row in self.rows.values()
            if row.owner_id == owner_id and person_id in (None, row.person_id)
        ]

    async def delete(self, owner_id, fact_id):
        if await self.get(owner_id, fact_id):
            del self.rows[fact_id]


class PostgresMemories:
    def __init__(self, pool: AsyncConnectionPool, seal: Seal):
        self._pool, self._seal = pool, seal

    async def save(self, fact, replaces):
        sealed = self._seal.close(fact.model_dump_json(include=_SEALED))
        async with self._pool.connection() as db:
            await db.execute(
                "delete from memories where owner_id = %s and id = any(%s)",
                (fact.owner_id, replaces),
            )
            await db.execute(
                "insert into memories (id, owner_id, person_id, sealed, created_at)"
                " values (%s, %s, %s, %s, %s) on conflict (id) do nothing",
                (fact.id, fact.owner_id, fact.person_id, sealed, fact.created_at),
            )

    async def get(self, owner_id, fact_id):
        found = await self._read(owner_id, "and id = %s", fact_id)
        return found[0] if found else None

    async def about(self, owner_id, person_id=None):
        if person_id is None:
            return await self._read(owner_id, "")
        return await self._read(owner_id, "and person_id = %s", person_id)

    async def delete(self, owner_id, fact_id):
        async with self._pool.connection() as db:
            await db.execute(
                "delete from memories where owner_id = %s and id = %s", (owner_id, fact_id)
            )

    async def _read(self, owner_id: UUID, where: str, *values) -> list[Fact]:
        async with as_user(self._pool, owner_id) as db:
            cursor = db.cursor(row_factory=dict_row)
            await cursor.execute(
                "select id, owner_id, person_id, sealed, created_at from memories"
                f" where owner_id = %s {where} order by created_at desc limit {MOST_READ}",
                (owner_id, *values),
            )
            # The newest, if there are more than can be read; then oldest first, as promised.
            rows = list(reversed(await cursor.fetchall()))
        return [fact for row in rows if (fact := self._opened(row))]

    def _opened(self, row: dict) -> Fact | None:
        text = self._seal.open(row.pop("sealed"))
        if text is None:
            log.error("a memory was sealed with another ENCRYPTION_KEY")
            return None
        return Fact.model_validate(json.loads(text) | row)
