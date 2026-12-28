"""Where the board is kept. Who may see an item is decided in `service.py`."""

from dataclasses import dataclass, field, fields
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4

from psycopg import sql
from psycopg.rows import class_row
from psycopg_pool import AsyncConnectionPool

from .models import Kind, State


@dataclass(frozen=True)
class Item:
    owner_id: UUID
    kind: Kind
    title: str
    byline: str | None = None
    year: int | None = None
    picture: str | None = None
    link: str | None = None
    is_private: bool = False
    state: State = "want"
    rating: int | None = None
    review: str | None = None
    dedicated_to: str | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


@dataclass(frozen=True)
class MeToo:
    item_id: UUID
    user_id: UUID


class Board(Protocol):
    async def add(self, item: Item) -> None: ...

    async def get(self, owner_id: UUID, item_id: UUID) -> Item | None: ...

    async def change(self, item: Item) -> bool:
        """False if it is gone, or another's."""

    async def delete(self, owner_id: UUID, item_id: UUID) -> bool: ...

    async def of(self, owner_id: UUID) -> list[Item]:
        """The newest first."""

    async def open_of(self, owners: list[UUID]) -> list[Item]:
        """What these people don't keep to themselves, the newest first."""

    async def said_to(self, owner_id: UUID) -> list[MeToo]:
        """Every "me too" on this person's items."""

    async def said_by(self, user_id: UUID) -> list[MeToo]: ...

    async def me_too(self, item_id: UUID, user_id: UUID, on: bool) -> None: ...

    async def forget_me_too(self, owner_id: UUID, user_id: UUID) -> None:
        """All that the one said on the other's items."""


class MemoryBoard:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self._items: dict[UUID, Item] = {}
        self._said: list[MeToo] = []

    def _where(self, wanted):
        found = [item for item in self._items.values() if wanted(item)]
        return sorted(found, key=lambda item: item.created_at, reverse=True)

    async def add(self, item):
        self._items[item.id] = item

    async def get(self, owner_id, item_id):
        item = self._items.get(item_id)
        return item if item and item.owner_id == owner_id else None

    async def change(self, item):
        if await self.get(item.owner_id, item.id) is None:
            return False
        self._items[item.id] = item
        return True

    async def delete(self, owner_id, item_id):
        if await self.get(owner_id, item_id) is None:
            return False
        del self._items[item_id]
        self._said = [row for row in self._said if row.item_id != item_id]
        return True

    async def of(self, owner_id):
        return self._where(lambda item: item.owner_id == owner_id)

    async def open_of(self, owners):
        return self._where(lambda item: item.owner_id in owners and not item.is_private)

    async def said_to(self, owner_id):
        return [row for row in self._said if self._items[row.item_id].owner_id == owner_id]

    async def said_by(self, user_id):
        return [row for row in self._said if row.user_id == user_id]

    async def me_too(self, item_id, user_id, on):
        row = MeToo(item_id, user_id)
        self._said = [other for other in self._said if other != row] + ([row] if on else [])

    async def forget_me_too(self, owner_id, user_id):
        for row in await self.said_to(owner_id):
            if row.user_id == user_id:
                await self.me_too(row.item_id, user_id, False)


COLUMNS = [f.name for f in fields(Item)]
_NAMES = sql.SQL(", ").join(map(sql.Identifier, COLUMNS))
_CHANGING = [name for name in COLUMNS if name not in ("id", "owner_id", "created_at")]


class PostgresBoard:
    """Only the server reads or writes the board."""

    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def add(self, item):
        query = sql.SQL("insert into board_items ({}) values ({})").format(
            _NAMES, sql.SQL(", ").join(map(sql.Placeholder, COLUMNS))
        )
        await self._run(query, vars(item))

    async def get(self, owner_id, item_id):
        found = await self._items("owner_id = %s and id = %s", owner_id, item_id)
        return found[0] if found else None

    async def change(self, item):
        query = sql.SQL(
            "update board_items set {} where id = %(id)s and owner_id = %(owner_id)s"
        ).format(
            sql.SQL(", ").join(
                sql.SQL("{} = {}").format(sql.Identifier(name), sql.Placeholder(name))
                for name in _CHANGING
            )
        )
        return await self._run(query, vars(item)) == 1

    async def delete(self, owner_id, item_id):
        query = "delete from board_items where owner_id = %s and id = %s"
        return await self._run(query, (owner_id, item_id)) == 1

    async def of(self, owner_id):
        return await self._items("owner_id = %s", owner_id)

    async def open_of(self, owners):
        return await self._items("owner_id = any(%s) and not is_private", owners)

    async def said_to(self, owner_id):
        return await self._read(
            MeToo,
            "select m.item_id, m.user_id from board_me_too m"
            " join board_items i on i.id = m.item_id where i.owner_id = %s",
            owner_id,
        )

    async def said_by(self, user_id):
        return await self._read(
            MeToo, "select item_id, user_id from board_me_too where user_id = %s", user_id
        )

    async def me_too(self, item_id, user_id, on):
        # The item may have been deleted a moment ago, and then there is nothing to add it to.
        query = (
            "insert into board_me_too (item_id, user_id)"
            " select id, %(user)s from board_items where id = %(item)s on conflict do nothing"
            if on
            else "delete from board_me_too where item_id = %(item)s and user_id = %(user)s"
        )
        await self._run(query, {"item": item_id, "user": user_id})

    async def forget_me_too(self, owner_id, user_id):
        await self._run(
            "delete from board_me_too using board_items i"
            " where i.id = item_id and i.owner_id = %s and user_id = %s",
            (owner_id, user_id),
        )

    async def _run(self, query, values) -> int:
        async with self._pool.connection() as db:
            return (await db.execute(query, values)).rowcount

    async def _items(self, where: str, *values: object) -> list[Item]:
        query = sql.SQL("select {} from board_items where {} order by created_at desc")
        return await self._read(Item, query.format(_NAMES, sql.SQL(where)), *values)

    async def _read[T](self, kind: type[T], query, *values: object) -> list[T]:
        async with self._pool.connection() as db:
            cursor = db.cursor(row_factory=class_row(kind))
            await cursor.execute(query, values)
            return await cursor.fetchall()
