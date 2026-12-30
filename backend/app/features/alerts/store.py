"""Where the bell's lines are kept. What each one says is decided when read, in `service.py`."""

from dataclasses import dataclass, field, fields, replace
from datetime import UTC, datetime
from typing import Literal, Protocol
from uuid import UUID, uuid4

from psycopg import sql
from psycopg.rows import class_row
from psycopg_pool import AsyncConnectionPool

Kind = Literal["linked", "board", "reply", "agreed", "moved", "cancelled", "talked", "weekly"]
# The bell shows this many, and older ones are never read.
SHOWN = 30


@dataclass(frozen=True)
class Alert:
    owner_id: UUID
    kind: Kind
    # The other one, in the owner's circle.
    person_id: UUID
    # What it is about, so that it is said once: the invite, or the board item.
    about_id: UUID
    # The item's name, for "board".
    title: str | None = None
    # The card in the owner's chat that goes with it, so that the bell can open the chat there.
    message_id: UUID | None = None
    read_at: datetime | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class AlertStore(Protocol):
    async def add(self, alert: Alert) -> None:
        """Kept once for its owner, kind and `about_id`. A second one changes nothing."""

    async def latest(self, owner_id: UUID) -> list[Alert]:
        """The newest first, at most SHOWN."""

    async def read_all(self, owner_id: UUID) -> None: ...


class MemoryAlerts:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self) -> None:
        self._rows: list[Alert] = []

    async def add(self, alert):
        key = (alert.owner_id, alert.kind, alert.about_id)
        if all((row.owner_id, row.kind, row.about_id) != key for row in self._rows):
            self._rows.append(alert)

    async def latest(self, owner_id):
        mine = [row for row in self._rows if row.owner_id == owner_id]
        return sorted(mine, key=lambda row: row.created_at, reverse=True)[:SHOWN]

    async def read_all(self, owner_id):
        at = datetime.now(UTC)
        self._rows = [
            replace(row, read_at=at) if row.owner_id == owner_id and not row.read_at else row
            for row in self._rows
        ]


COLUMNS = [f.name for f in fields(Alert)]
_NAMES = sql.SQL(", ").join(map(sql.Identifier, COLUMNS))


class PostgresAlerts:
    """Only the server reads or writes them."""

    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def add(self, alert):
        query = sql.SQL(
            "insert into alerts ({}) values ({}) on conflict (owner_id, kind, about_id) do nothing"
        ).format(_NAMES, sql.SQL(", ").join(map(sql.Placeholder, COLUMNS)))
        async with self._pool.connection() as db:
            await db.execute(query, {name: getattr(alert, name) for name in COLUMNS})

    async def latest(self, owner_id):
        query = sql.SQL(
            "select {} from alerts where owner_id = %s order by created_at desc limit %s"
        ).format(_NAMES)
        async with self._pool.connection() as db:
            cursor = db.cursor(row_factory=class_row(Alert))
            await cursor.execute(query, (owner_id, SHOWN))
            return await cursor.fetchall()

    async def read_all(self, owner_id):
        async with self._pool.connection() as db:
            await db.execute(
                "update alerts set read_at = now() where owner_id = %s and read_at is null",
                (owner_id,),
            )
