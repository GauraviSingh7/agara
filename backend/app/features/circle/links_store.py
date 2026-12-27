"""Where invites are kept, and the one place that links two accounts or takes them apart.

A link is two rows in `people`, one in each circle. They are always changed together.
"""

from dataclasses import dataclass, field, fields, replace
from datetime import datetime
from typing import Protocol
from uuid import UUID, uuid4

import psycopg
from psycopg import sql
from psycopg.rows import class_row
from psycopg_pool import AsyncConnectionPool

from app.features.moments.models import now

from .queries import MemoryPeople


@dataclass(frozen=True)
class Invite:
    owner_id: UUID
    # Who it is for, in the owner's circle.
    person_id: UUID
    token_hash: str
    expires_at: datetime
    # Who answered, and the owner in that person's circle.
    answered_by: UUID | None = None
    answered_person: UUID | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=now)

    @property
    def is_open(self) -> bool:
        return self.answered_by is None and self.expires_at > now()


@dataclass(frozen=True)
class Side:
    """One account's row for the other."""

    owner_id: UUID
    person_id: UUID


class LinkStore(Protocol):
    async def invite(self, invite: Invite) -> None:
        """Keep it, in place of any earlier one for the same person."""

    async def by_token(self, token_hash: str) -> Invite | None: ...

    async def of(self, user_id: UUID) -> list[Invite]:
        """Those this person sent, and those they answered."""

    async def answer(self, invite_id: UUID, user_id: UUID, person_id: UUID) -> bool:
        """The first answer counts. False if it was answered, replaced or too late."""

    async def drop(self, user_id: UUID, person_id: UUID) -> None:
        """Delete the invite for this person, or this one's own answer to theirs."""

    async def link(
        self, owner_id: UUID, person_id: UUID, invite_id: UUID
    ) -> tuple[Side, Side] | None:
        """The owner confirms who answered. Both rows change, or neither. None if it can't be."""

    async def linked(self, owner_id: UUID, person_id: UUID) -> tuple[Side, Side] | None:
        """This row and the other's, if the two are linked."""

    async def unlink(self, owner_id: UUID, person_id: UUID) -> None:
        """Both rows, and for either of the two to ask."""


class MemoryLinks:
    """For tests, and for working without a database. Forgets everything on restart.

    Nothing here waits, so nothing can come between its lines.
    """

    def __init__(self, people: MemoryPeople):
        self._people = people.rows
        self._rows: dict[UUID, Invite] = {}

    def _invites(self) -> list[Invite]:
        """Without those of people who were removed since, as the database does by itself."""
        for row in list(self._rows.values()):
            if row.person_id not in self._people or (
                row.answered_person and row.answered_person not in self._people
            ):
                del self._rows[row.id]
        return list(self._rows.values())

    async def invite(self, invite):
        for row in self._invites():
            if row.person_id == invite.person_id:
                del self._rows[row.id]
        self._rows[invite.id] = invite

    async def by_token(self, token_hash):
        return next((row for row in self._invites() if row.token_hash == token_hash), None)

    async def of(self, user_id):
        return [row for row in self._invites() if user_id in (row.owner_id, row.answered_by)]

    async def answer(self, invite_id, user_id, person_id):
        row = next((row for row in self._invites() if row.id == invite_id), None)
        if row is None or not row.is_open:
            return False
        self._rows[row.id] = replace(row, answered_by=user_id, answered_person=person_id)
        return True

    async def drop(self, user_id, person_id):
        for row in self._invites():
            if (user_id, person_id) in (
                (row.owner_id, row.person_id),
                (row.answered_by, row.answered_person),
            ):
                del self._rows[row.id]

    async def link(self, owner_id, person_id, invite_id):
        row = next((row for row in self._invites() if row.id == invite_id), None)
        if row is None or row.answered_by is None or (row.owner_id, row.person_id) != (
            owner_id,
            person_id,
        ):
            return None
        mine, theirs = self._people[person_id], self._people[row.answered_person]
        pair = {(owner_id, row.answered_by), (row.answered_by, owner_id)}
        if mine.linked_id or theirs.linked_id or any(
            (p.owner_id, p.linked_id) in pair for p in self._people.values()
        ):
            return None
        self._people[mine.id] = replace(mine, linked_id=row.answered_by)
        self._people[theirs.id] = replace(theirs, linked_id=owner_id)
        for other in self._invites():
            if {other.person_id, other.answered_person} & {mine.id, theirs.id}:
                del self._rows[other.id]
        return Side(owner_id, mine.id), Side(row.answered_by, theirs.id)

    async def linked(self, owner_id, person_id):
        mine = self._people.get(person_id)
        if mine is None or mine.owner_id != owner_id or mine.linked_id is None:
            return None
        for row in self._people.values():
            if (row.owner_id, row.linked_id) == (mine.linked_id, owner_id):
                return Side(owner_id, mine.id), Side(row.owner_id, row.id)
        return None

    async def unlink(self, owner_id, person_id):
        if sides := await self.linked(owner_id, person_id):
            for side in sides:
                self._people[side.person_id] = replace(
                    self._people[side.person_id], linked_id=None
                )


COLUMNS = [f.name for f in fields(Invite)]
_NAMES = sql.SQL(", ").join(map(sql.Identifier, COLUMNS))


class PostgresLinks:
    """Only the server reads or writes invites."""

    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def invite(self, invite):
        changing = [name for name in COLUMNS if name != "person_id"]
        query = sql.SQL(
            "insert into people_invites ({}) values ({}) on conflict (person_id) do update set {}"
        ).format(
            _NAMES,
            sql.SQL(", ").join(map(sql.Placeholder, COLUMNS)),
            sql.SQL(", ").join(
                sql.SQL("{0} = excluded.{0}").format(sql.Identifier(name)) for name in changing
            ),
        )
        async with self._pool.connection() as db:
            await db.execute(query, {name: getattr(invite, name) for name in COLUMNS})

    async def by_token(self, token_hash):
        found = await self._read("token_hash = %s", token_hash)
        return found[0] if found else None

    async def of(self, user_id):
        return await self._read("%s in (owner_id, answered_by)", user_id)

    async def answer(self, invite_id, user_id, person_id):
        async with self._pool.connection() as db:
            done = await db.execute(
                "update people_invites set answered_by = %s, answered_person = %s"
                " where id = %s and answered_by is null and expires_at > %s",
                (user_id, person_id, invite_id, now()),
            )
            return done.rowcount == 1

    async def drop(self, user_id, person_id):
        async with self._pool.connection() as db:
            await db.execute(
                "delete from people_invites where (owner_id = %(me)s and person_id = %(person)s)"
                " or (answered_by = %(me)s and answered_person = %(person)s)",
                {"me": user_id, "person": person_id},
            )

    async def link(self, owner_id, person_id, invite_id):
        try:
            async with self._pool.connection() as db, db.transaction():
                cursor = await db.execute(
                    "delete from people_invites where id = %s and owner_id = %s and person_id = %s"
                    " and answered_by is not null returning answered_by, answered_person",
                    (invite_id, owner_id, person_id),
                )
                found = await cursor.fetchone()
                if found is None:
                    return None
                other_id, their_person = found
                sides = Side(owner_id, person_id), Side(other_id, their_person)
                for side, linked_id in zip(sides, (other_id, owner_id), strict=True):
                    done = await db.execute(
                        "update people set linked_id = %s"
                        " where id = %s and owner_id = %s and linked_id is null",
                        (linked_id, side.person_id, side.owner_id),
                    )
                    if done.rowcount != 1:
                        raise psycopg.Rollback
                # Such as when each had invited the other.
                await db.execute(
                    "delete from people_invites"
                    " where person_id = any(%(ids)s) or answered_person = any(%(ids)s)",
                    {"ids": [person_id, their_person]},
                )
                return sides
        except psycopg.errors.UniqueViolation:
            # They are linked already, through somebody else in one of the two circles.
            return None
        return None

    async def linked(self, owner_id, person_id):
        async with self._pool.connection() as db:
            cursor = await db.execute(
                "select theirs.owner_id, theirs.id from people mine join people theirs"
                " on theirs.owner_id = mine.linked_id and theirs.linked_id = mine.owner_id"
                " where mine.id = %s and mine.owner_id = %s",
                (person_id, owner_id),
            )
            found = await cursor.fetchone()
            return found and (Side(owner_id, person_id), Side(*found))

    async def unlink(self, owner_id, person_id):
        async with self._pool.connection() as db:
            await db.execute(
                "update people set linked_id = null from people mine"
                " where mine.id = %s and mine.owner_id = %s and mine.linked_id is not null"
                " and ((people.owner_id = mine.owner_id and people.linked_id = mine.linked_id)"
                " or (people.owner_id = mine.linked_id and people.linked_id = mine.owner_id))",
                (person_id, owner_id),
            )

    async def _read(self, where: str, value: object) -> list[Invite]:
        query = sql.SQL("select {} from people_invites where {}").format(_NAMES, sql.SQL(where))
        async with self._pool.connection() as db:
            cursor = db.cursor(row_factory=class_row(Invite))
            await cursor.execute(query, (value,))
            return await cursor.fetchall()
