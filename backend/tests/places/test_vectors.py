import json
import os
from pathlib import Path

import httpx
import psycopg
import pytest
from psycopg.conninfo import make_conninfo
from psycopg_pool import AsyncConnectionPool

from app.db.migrate import MIGRATIONS, migrate
from app.features.places.embed import (
    NoEmbedder,
    PlaceText,
    SarvamEmbedder,
    SearchWords,
)
from app.features.places.search import read_words
from app.features.places.settings import PlaceSettings, embedder_from
from app.features.places.vectors import PostgresVectors, VectorsInMemory, find_by_meaning

from .made_up import TODAY, made_up

PLACES = [
    made_up("book-nook", kind="market", appeal=40),
    made_up("song-hall", kind="museum_or_show", appeal=60),
    made_up("secret-unchecked", checked_on=None),
]
# A sentence with everything that must never leave: a name, a memory and where someone is.
SENTENCE = "Dadi ka ghutna dard karta hai, 12 Palm Street ke paas kitabein padhne ki jagah"


class Words:
    """An embedder that only knows about books."""

    model = "test"

    def __init__(self, fails=False):
        self.sent, self.fails = [], fails

    async def embed(self, items):
        if self.fails:
            raise RuntimeError("down")
        self.sent += [item.prompted for item in items]
        return [[1.0, 0.0] if "book" in item.text.lower() else [0.0, 1.0] for item in items]


async def ids(vectors, embedder, words=SENTENCE):
    found = await find_by_meaning(PLACES, words, vectors, embedder, today=TODAY)
    return [p.id for p in found]


async def test_meaning_only_reorders_what_may_be_suggested():
    vectors, embedder = VectorsInMemory(), Words()
    assert await ids(vectors, NoEmbedder()) == ["song-hall", "book-nook"]
    assert await ids(vectors, embedder) == ["book-nook", "song-hall"]
    assert not any("secret" in text.lower() for text in embedder.sent)


async def test_only_public_facts_and_our_own_words_are_sent():
    embedder = Words()
    await ids(VectorsInMemory(), embedder)
    assert embedder.sent[-1] == "task: search result | query: books"
    everything = " ".join(embedder.sent).lower()
    for private in ("dadi", "ghutna", "palm", "kitabein", "padhne"):
        assert private not in everything


async def test_places_are_sent_again_only_when_their_facts_change():
    vectors, embedder = VectorsInMemory(), Words()
    await ids(vectors, embedder)
    await ids(vectors, embedder)
    assert len(embedder.sent) == 2 + 1 + 1


async def test_a_failing_embedder_leaves_the_plain_answer():
    assert await ids(VectorsInMemory(), Words(fails=True)) == ["song-hall", "book-nook"]


async def test_nothing_is_sent_without_words_of_ours():
    embedder = Words()
    await ids(VectorsInMemory(), embedder, "Dadi ke liye kuch")
    assert embedder.sent == []


def test_free_text_cannot_be_made_into_something_to_send():
    for words in (("Dadi",), ("quiet", SENTENCE), "quiet"):
        with pytest.raises(ValueError):
            SearchWords(words)
    with pytest.raises(TypeError):
        PlaceText(SENTENCE)
    assert SearchWords.of(read_words(SENTENCE)).words == ("books",)


def sarvam(handle, **more):
    return SarvamEmbedder("key", transport=httpx.MockTransport(handle), **more)


async def test_the_sarvam_call():
    seen = []

    def handle(request):
        seen.append(request)
        rows = [{"index": 1, "embedding": [0, 1]}, {"index": 0, "embedding": [1, 0]}]
        return httpx.Response(200, json={"data": rows})

    items = [PlaceText(PLACES[0]), SearchWords(("quiet",))]
    assert await sarvam(handle).embed(items) == [[1.0, 0.0], [0.0, 1.0]]
    assert str(seen[0].url) == "https://api.sarvam.ai/v2/embeddings"
    assert seen[0].headers["api-subscription-key"] == "key"
    body = json.loads(seen[0].content)
    assert body["model"] == "embeddinggemma-2"
    assert body["input"][0].startswith("title: Book Nook | text: Book Nook, ")
    assert body["input"][1] == "task: search result | query: quiet"
    with pytest.raises(TypeError):
        await sarvam(handle).embed([SENTENCE])
    assert len(seen) == 1


@pytest.mark.parametrize(
    "answer",
    [
        httpx.Response(429),
        httpx.Response(200, text="not json"),
        httpx.Response(200, json={"data": []}),
        httpx.Response(200, json={"data": [{"index": 0, "embedding": []}]}),
    ],
)
async def test_a_bad_answer_is_no_answer(answer):
    assert await sarvam(lambda _: answer).embed([SearchWords(("quiet",))]) is None


async def test_the_daily_limit_is_kept_to():
    class Spent:
        async def allows(self, paise):
            return False

    def handle(_):
        raise AssertionError("nothing should be sent")

    assert await sarvam(handle, limit=Spent()).embed([SearchWords(("quiet",))]) is None


def test_off_unless_turned_on():
    assert isinstance(embedder_from(PlaceSettings(_env_file=None)), NoEmbedder)
    on = PlaceSettings(_env_file=None, places_embedder="sarvam", sarvam_api_key="k")
    assert isinstance(embedder_from(on), SarvamEmbedder)


@pytest.fixture
def own_database():
    """A database of this file's own, so that tests running beside these can't wipe it."""
    server = os.environ.get("TEST_DATABASE_URL")
    if not server:
        pytest.skip("TEST_DATABASE_URL is not set")
    name = "agara_places_test"
    drop = f"drop database if exists {name} with (force)"
    with psycopg.connect(server, autocommit=True) as admin:
        admin.execute(drop)
        admin.execute(f"create database {name}")
    url = make_conninfo(server, dbname=name)
    try:
        with psycopg.connect(url, autocommit=True) as db:
            stub = Path(__file__).parents[2] / "db" / "local" / "supabase_stub.sql"
            db.execute(stub.read_text())
        yield url
    finally:
        with psycopg.connect(server, autocommit=True) as admin:
            admin.execute(drop)


async def test_a_database_without_pgvector(own_database, tmp_path):
    with psycopg.connect(own_database) as db:
        if db.execute("select 1 from pg_available_extensions where name = 'vector'").fetchone():
            pytest.skip("this server has pgvector")
    sql = (MIGRATIONS / "0045_place_vectors.sql").read_text()
    (tmp_path / "0045_place_vectors.sql").write_text(sql)
    assert migrate(own_database, tmp_path) == ["0045_place_vectors.sql"]
    with psycopg.connect(own_database) as db:
        assert db.execute("select to_regclass('place_vectors')").fetchone() == (None,)
    async with AsyncConnectionPool(own_database, open=False) as pool:
        vectors, embedder = PostgresVectors(pool), Words()
        assert not await vectors.ready()
        assert await ids(vectors, embedder) == ["song-hall", "book-nook"]
        assert embedder.sent == []
