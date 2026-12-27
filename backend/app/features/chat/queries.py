"""Where the chat is kept. Only the server writes, as a card can show someone else's thought."""

from dataclasses import fields, replace
from datetime import datetime
from typing import Protocol
from uuid import UUID

from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool
from pydantic import TypeAdapter

from app.features.thoughts.queries import as_user

from .models import Card, ChatMessage

COLUMNS = [f.name for f in fields(ChatMessage)]
MOST_SHOWN = 40
_cards = TypeAdapter(Card)


class ChatStore(Protocol):
    async def add(self, message: ChatMessage) -> bool:
        """Save it. False if it was already there, and then nothing changes."""

    async def get(self, owner_id: UUID, message_id: UUID) -> ChatMessage | None: ...

    async def some(self, owner_id: UUID, message_ids: list[UUID]) -> list[ChatMessage]:
        """Those of them that are there, in any order."""

    async def latest(self, owner_id: UUID, since: datetime | None = None) -> list[ChatMessage]:
        """The newest messages, oldest first. With `since`, only what came after it."""

    async def set_words(self, owner_id: UUID, message_id: UUID, words: str) -> None: ...

    async def set_card(self, owner_id: UUID, message_id: UUID, card: Card) -> None: ...

    async def swap_card(self, owner_id: UUID, message_id: UUID, was: Card, card: Card) -> bool:
        """Set the card only if it is still `was`, so that work done meanwhile is not undone."""


class MemoryChat:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self.rows: dict[UUID, ChatMessage] = {}

    async def add(self, message):
        return self.rows.setdefault(message.id, message) is message

    async def get(self, owner_id, message_id):
        row = self.rows.get(message_id)
        return row if row and row.owner_id == owner_id else None

    async def some(self, owner_id, message_ids):
        found = [await self.get(owner_id, message_id) for message_id in message_ids]
        return [row for row in found if row]

    async def latest(self, owner_id, since=None):
        found = [
            row
            for row in self.rows.values()
            if row.owner_id == owner_id and (since is None or row.created_at > since)
        ]
        return sorted(found, key=lambda row: row.created_at)[-MOST_SHOWN:]

    async def set_words(self, owner_id, message_id, words):
        await self._change(owner_id, message_id, words=words)

    async def set_card(self, owner_id, message_id, card):
        await self._change(owner_id, message_id, card=card)

    async def swap_card(self, owner_id, message_id, was, card):
        row = await self.get(owner_id, message_id)
        if row is None or row.card != was:
            return False
        await self.set_card(owner_id, message_id, card)
        return True

    async def _change(self, owner_id, message_id, **changes):
        if row := await self.get(owner_id, message_id):
            self.rows[message_id] = replace(row, **changes)


class PostgresChat:
    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def add(self, message):
        query = sql.SQL(
            "insert into chat_messages ({}) values ({}) on conflict (id) do nothing"
        ).format(_names(), sql.SQL(", ").join(map(sql.Placeholder, COLUMNS)))
        # Field by field, as a card is not a dataclass.
        values = {name: getattr(message, name) for name in COLUMNS}
        if message.card:
            values["card"] = _to_json(message.card)
        async with self._pool.connection() as db:
            return (await db.execute(query, values)).rowcount == 1

    async def get(self, owner_id, message_id):
        found = await self._read(
            owner_id,
            "select {} from chat_messages where owner_id = %s and id = %s",
            message_id,
        )
        return found[0] if found else None

    async def some(self, owner_id, message_ids):
        return await self._read(
            owner_id,
            "select {} from chat_messages where owner_id = %s and id = any(%s)",
            message_ids,
        )

    async def latest(self, owner_id, since=None):
        found = await self._read(
            owner_id,
            "select {} from chat_messages where owner_id = %s"
            " and (%s::timestamptz is null or created_at > %s) order by created_at desc limit %s",
            since,
            since,
            MOST_SHOWN,
        )
        return found[::-1]

    async def set_words(self, owner_id, message_id, words):
        await self._write("words", words, owner_id, message_id)

    async def set_card(self, owner_id, message_id, card):
        await self._write("card", _to_json(card), owner_id, message_id)

    async def swap_card(self, owner_id, message_id, was, card):
        async with self._pool.connection() as db, db.transaction():
            # Locked, so that nothing changes it between the look and the write. It is compared as
            # a card and not as JSON, as an older row lacks the newer fields.
            cursor = await db.execute(
                "select card from chat_messages where owner_id = %s and id = %s for update",
                (owner_id, message_id),
            )
            row = await cursor.fetchone()
            if not row or not row[0] or _cards.validate_python(row[0]) != was:
                return False
            await db.execute(
                "update chat_messages set card = %s where owner_id = %s and id = %s",
                (_to_json(card), owner_id, message_id),
            )
        return True

    async def _read(self, owner_id: UUID, query: str, *values) -> list[ChatMessage]:
        async with as_user(self._pool, owner_id) as db:
            cursor = db.cursor(row_factory=dict_row)
            await cursor.execute(sql.SQL(query).format(_names()), (owner_id, *values))
            rows = await cursor.fetchall()
        return [
            ChatMessage(**row | {"card": row["card"] and _cards.validate_python(row["card"])})
            for row in rows
        ]

    async def _write(self, column: str, value: object, owner_id: UUID, message_id: UUID) -> None:
        query = sql.SQL("update chat_messages set {} = %s where owner_id = %s and id = %s")
        async with self._pool.connection() as db:
            await db.execute(query.format(sql.Identifier(column)), (value, owner_id, message_id))


def _to_json(card: Card) -> Jsonb:
    return Jsonb(card.model_dump(mode="json"))


def _names() -> sql.Composed:
    return sql.SQL(", ").join(map(sql.Identifier, COLUMNS))
