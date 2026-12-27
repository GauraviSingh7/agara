"""Where people are kept. Every call names the owner, and only sees that owner's people."""

from dataclasses import asdict, fields, replace
from typing import Protocol
from uuid import UUID

from psycopg import sql
from psycopg.rows import class_row
from psycopg_pool import AsyncConnectionPool

from app.core.rhythm import Rhythm
from app.features.thoughts.queries import as_user

from .models import Added

COLUMNS = [field.name for field in fields(Added)]
_CHANGING = [name for name in COLUMNS if name not in ("id", "owner_id", "created_at", "linked_id")]


class PeopleStore(Protocol):
    async def get(self, owner_id: UUID, person_id: UUID) -> Added | None: ...

    async def all(self, owner_id: UUID) -> list[Added]:
        """In the order they were added."""

    async def save(self, person: Added) -> None:
        """Add or change them, but not whether they are linked. Someone else's person is never
        changed."""

    async def delete(self, owner_id: UUID, person_id: UUID) -> None: ...


class MemoryPeople:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self.rows: dict[UUID, Added] = {}

    async def get(self, owner_id, person_id):
        row = self.rows.get(person_id)
        return row if row and row.owner_id == owner_id else None

    async def all(self, owner_id):
        return [row for row in self.rows.values() if row.owner_id == owner_id]

    async def save(self, person):
        before = self.rows.get(person.id, person)
        if before.owner_id == person.owner_id:
            self.rows[person.id] = replace(person, linked_id=before.linked_id)

    async def delete(self, owner_id, person_id):
        if await self.get(owner_id, person_id):
            del self.rows[person_id]


class PostgresPeople:
    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def get(self, owner_id, person_id):
        found = await self._read(owner_id, sql.SQL("and id = %s"), person_id)
        return found[0] if found else None

    async def all(self, owner_id):
        return await self._read(owner_id, sql.SQL(""))

    async def save(self, person):
        query = sql.SQL(
            "insert into people ({}) values ({}) on conflict (id) do update set {}"
            " where people.owner_id = excluded.owner_id"
        ).format(
            _names(COLUMNS),
            sql.SQL(", ").join(map(sql.Placeholder, COLUMNS)),
            sql.SQL(", ").join(
                sql.SQL("{0} = excluded.{0}").format(sql.Identifier(name)) for name in _CHANGING
            ),
        )
        async with self._pool.connection() as db:
            await db.execute(query, asdict(person) | {"rhythm": person.rhythm.value})

    async def delete(self, owner_id, person_id):
        async with self._pool.connection() as db:
            await db.execute(
                "delete from people where owner_id = %s and id = %s", (owner_id, person_id)
            )

    async def _read(self, owner_id: UUID, where: sql.SQL, *values) -> list[Added]:
        query = sql.SQL(
            "select {} from people where owner_id = %s {} order by created_at, id"
        ).format(_names(COLUMNS), where)
        async with as_user(self._pool, owner_id) as db:
            cursor = db.cursor(row_factory=class_row(Added))
            await cursor.execute(query, (owner_id, *values))
            return [replace(row, rhythm=Rhythm(row.rhythm)) for row in await cursor.fetchall()]


def _names(columns: list[str]) -> sql.Composed:
    return sql.SQL(", ").join(map(sql.Identifier, columns))
