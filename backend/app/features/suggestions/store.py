"""Where sets are kept. Server only, to read as well as to write: a set holds both people's fits."""

from collections.abc import Iterable
from dataclasses import asdict, fields, replace
from datetime import datetime
from typing import Protocol
from uuid import UUID

from psycopg import sql
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import AsyncConnectionPool

from app.features.moments.models import Window
from app.features.places.models import Place, Stretch

from .sets import Card, State, SuggestionSet, Time

COLUMNS = [f.name for f in fields(SuggestionSet)]


class SetStore(Protocol):
    async def add(self, new: SuggestionSet, most: int, since: datetime) -> SuggestionSet | None:
        """Save it, unless the pair already has `most` sets made since then: then None. A set
        with the same id is returned as it is, and nothing changes."""

    async def get(self, set_id: UUID) -> SuggestionSet | None: ...

    async def of_moment(self, moment_id: UUID) -> SuggestionSet | None:
        """The set that became this meeting."""

    async def of_pair(self, one: UUID, two: UUID, since: datetime) -> list[SuggestionSet]:
        """What these two have been shown, whoever asked. Oldest first."""

    async def move(self, changed: SuggestionSet, was: State) -> bool:
        """Save it, only if it is still in the state `was`. The first tap wins."""


class MemorySets:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self.rows: dict[UUID, SuggestionSet] = {}

    async def add(self, new, most, since):
        if new.id in self.rows:
            return self.rows[new.id]
        if len(await self.of_pair(new.asker_id, new.other_id, since)) >= most:
            return None
        self.rows[new.id] = new
        return new

    async def get(self, set_id):
        return self.rows.get(set_id)

    async def of_moment(self, moment_id):
        return next((row for row in self.rows.values() if row.moment_id == moment_id), None)

    async def of_pair(self, one, two, since):
        found = [
            row
            for row in self.rows.values()
            if {row.asker_id, row.other_id} == {one, two} and row.created_at >= since
        ]
        return sorted(found, key=lambda row: row.created_at)

    async def move(self, changed, was):
        row = self.rows.get(changed.id)
        if row is None or row.state != was:
            return False
        self.rows[changed.id] = replace(changed)
        return True


_OF_PAIR = (
    "least(asker_id, other_id) = least(%s::uuid, %s::uuid)"
    " and greatest(asker_id, other_id) = greatest(%s::uuid, %s::uuid) and created_at >= %s"
)


class PostgresSets:
    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def add(self, new, most, since):
        pair = (new.asker_id, new.other_id) * 2
        insert = sql.SQL("insert into suggestion_sets ({}) values ({})").format(
            _names(COLUMNS), sql.SQL(", ").join(map(sql.Placeholder, COLUMNS))
        )
        async with self._pool.connection() as db, db.transaction():
            # Two taps at once must not both count the sets before either has saved.
            await db.execute(
                "select pg_advisory_xact_lock(hashtextextended("
                "least(%s::uuid, %s::uuid)::text || greatest(%s::uuid, %s::uuid)::text, 0))",
                pair,
            )
            if found := await self._all(db, "id = %s", new.id):
                return found[0]
            if len(await self._all(db, _OF_PAIR, *pair, since)) >= most:
                return None
            await db.execute(insert, _row(new))
        return new

    async def get(self, set_id):
        async with self._pool.connection() as db:
            found = await self._all(db, "id = %s", set_id)
        return found[0] if found else None

    async def of_moment(self, moment_id):
        async with self._pool.connection() as db:
            found = await self._all(db, "moment_id = %s", moment_id)
        return found[0] if found else None

    async def of_pair(self, one, two, since):
        async with self._pool.connection() as db:
            return await self._all(db, _OF_PAIR, one, two, one, two, since)

    async def move(self, changed, was):
        columns = [name for name in COLUMNS if name != "id"]
        update = sql.SQL(
            "update suggestion_sets set ({}) = ({}) where id = %(id)s and state = %(was)s"
        ).format(_names(columns), sql.SQL(", ").join(map(sql.Placeholder, columns)))
        async with self._pool.connection() as db:
            return (await db.execute(update, _row(changed) | {"was": was})).rowcount == 1

    async def _all(self, db, where: str, *values) -> list[SuggestionSet]:
        cursor = db.cursor(row_factory=dict_row)
        query = "select {} from suggestion_sets where " + where + " order by created_at"
        await cursor.execute(sql.SQL(query).format(_names(COLUMNS)), values)
        return [_set(row) for row in await cursor.fetchall()]


def _row(one: SuggestionSet) -> dict:
    values = {name: getattr(one, name) for name in COLUMNS}
    values["cards"] = Jsonb([asdict(card) for card in one.cards])
    values["windows"] = Jsonb(
        [{"start": w.start.isoformat(), "end": w.end.isoformat()} for w in one.windows]
    )
    values["times"] = Jsonb(
        [{"start": t.start.isoformat(), "place_ids": list(t.place_ids)} for t in one.times]
    )
    values["places"] = Jsonb([asdict(place) for place in one.places])
    return values


def _set(row: dict) -> SuggestionSet:
    cards = tuple(
        Card(
            **card
            | {
                "asker_reasons": tuple(card["asker_reasons"]),
                "other_reasons": tuple(card["other_reasons"]),
            }
        )
        for card in row["cards"]
    )
    windows = tuple(Window(_when(w["start"]), _when(w["end"])) for w in row["windows"])
    times = tuple(Time(_when(t["start"]), tuple(t["place_ids"])) for t in row["times"])
    places = tuple(map(_place, row["places"]))
    read = {"cards": cards, "windows": windows, "times": times, "places": places}
    return SuggestionSet(**row | read)


def _place(saved: dict) -> Place:
    hours = saved["hours"] and tuple(
        None if day is None else tuple(Stretch(*stretch) for stretch in day)
        for day in saved["hours"]
    )
    tuples = {"moods": tuple(saved["moods"]), "festivals": tuple(saved["festivals"])}
    return Place(**saved | tuples | {"hours": hours})


def _when(text: str) -> datetime:
    return datetime.fromisoformat(text)


def _names(columns: Iterable[str]) -> sql.Composed:
    return sql.SQL(", ").join(map(sql.Identifier, columns))
