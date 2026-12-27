"""Search by meaning, for public places only. It can only reorder what the plain search found.

So a vague wish never brings in a place that fails a need or has not been checked. With no
embedder, no table, no pgvector or any failure, the plain order stands.
"""

import hashlib
import logging
import math
from collections.abc import Iterable
from typing import Protocol

from psycopg_pool import AsyncConnectionPool

from .embed import Embedder, NoEmbedder, PlaceText, SearchWords
from .models import Kind, Need, Place
from .search import areas_of, find, read_words

log = logging.getLogger("agara.places")


class PlaceVectors(Protocol):
    async def ready(self) -> bool: ...

    async def hashes(self, model: str) -> dict[str, str]:
        """For each stored place, the mark of the text its vector was made from."""

    async def save(self, model: str, rows: list[tuple[str, str, list[float]]]) -> None:
        """Keep (place id, text mark, vector) for each, over what was there."""

    async def nearest(self, model: str, vector: list[float], ids: list[str]) -> list[str]:
        """These places, the closest in meaning first. Ones with no vector are left out."""


class VectorsInMemory:
    """For tests, and for working without a database."""

    def __init__(self):
        self.rows: dict[tuple[str, str], tuple[str, list[float]]] = {}

    async def ready(self):
        return True

    async def hashes(self, model):
        return {place: mark for (place, m), (mark, _) in self.rows.items() if m == model}

    async def save(self, model, rows):
        for place, mark, vector in rows:
            self.rows[place, model] = (mark, vector)

    async def nearest(self, model, vector, ids):
        def closeness(place):
            other = self.rows[place, model][1]
            size = math.hypot(*vector) * math.hypot(*other)
            return sum(a * b for a, b in zip(vector, other, strict=True)) / (size or 1)

        return sorted((i for i in ids if (i, model) in self.rows), key=closeness, reverse=True)


class PostgresVectors:
    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def ready(self):
        # The table is only made where pgvector exists. See migration 0045.
        async with self._pool.connection() as db:
            found = await db.execute("select to_regclass('public.place_vectors') is not null")
            return (await found.fetchone())[0]

    async def hashes(self, model):
        async with self._pool.connection() as db:
            found = await db.execute(
                "select place_id, text_hash from place_vectors where model = %s", (model,)
            )
            return dict(await found.fetchall())

    async def save(self, model, rows):
        async with self._pool.connection() as db, db.cursor() as cursor:
            await cursor.executemany(
                "insert into place_vectors (place_id, model, text_hash, embedding)"
                " values (%s, %s, %s, %s::vector) on conflict (place_id, model)"
                " do update set text_hash = excluded.text_hash, embedding = excluded.embedding",
                [(place, model, mark, _written(vector)) for place, mark, vector in rows],
            )

    async def nearest(self, model, vector, ids):
        async with self._pool.connection() as db:
            found = await db.execute(
                "select place_id from place_vectors where model = %s and place_id = any(%s)"
                " order by embedding <=> %s::vector, place_id",
                (model, ids, _written(vector)),
            )
            return [place for (place,) in await found.fetchall()]


def _written(vector: list[float]) -> str:
    return f"[{','.join(map(repr, vector))}]"


async def find_by_meaning(
    places: Iterable[Place],
    words: str,
    vectors: PlaceVectors,
    embedder: Embedder,
    area: str | None = None,
    kind: Kind | None = None,
    *,
    needs: Iterable[Need] = (),
    max_price: int | None = None,
    today=None,
) -> list[Place]:
    """What `find` returns, with the closest in meaning first when that can be worked out.

    `words` is read here by plain code. Only our own words for it are ever sent out.
    """
    places = list(places)
    found = find(places, words, area, kind, needs=needs, max_price=max_price, today=today)
    wanted = SearchWords.of(read_words(words, areas_of(places)))
    if len(found) < 2 or not wanted.words or embedder.model == NoEmbedder.model:
        return found
    try:
        return await _ordered(found, wanted, vectors, embedder) or found
    except Exception as error:
        # A missing table or extension must never cost anyone their answer.
        log.warning("search_by_meaning result=%s", type(error).__name__)
        return found


async def _ordered(
    found: list[Place], wanted: SearchWords, vectors: PlaceVectors, embedder: Embedder
) -> list[Place] | None:
    if not await vectors.ready():
        return None
    stored = await vectors.hashes(embedder.model)
    texts = {place.id: PlaceText(place) for place in found}
    marks = {i: hashlib.sha256(t.prompted.encode()).hexdigest() for i, t in texts.items()}
    # Only places that are new or whose facts changed are sent again.
    stale = [i for i in texts if stored.get(i) != marks[i]]
    if stale:
        made = await embedder.embed([texts[i] for i in stale])
        if made is None:
            return None
        await vectors.save(
            embedder.model,
            [(i, marks[i], vector) for i, vector in zip(stale, made, strict=True)],
        )
    asked = await embedder.embed([wanted])
    if asked is None:
        return None
    order = await vectors.nearest(embedder.model, asked[0], list(texts))
    position = {place: at for at, place in enumerate(order)}
    return sorted(found, key=lambda place: position.get(place.id, len(position)))
