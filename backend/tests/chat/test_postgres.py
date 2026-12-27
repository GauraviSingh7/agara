"""The chat and moments on a real Postgres. See `database_url` in tests/conftest.py."""

import asyncio
from dataclasses import replace
from datetime import timedelta

import psycopg
import pytest
from cryptography.fernet import Fernet

from app.agent.times import When
from app.agent.understand import Request
from app.db.pool import make_pool
from app.features.chat.models import CallCard, ChatMessage, MomentCard, PlanCard, TalkedCard
from app.features.chat.queries import PostgresChat
from app.features.memories.models import Fact
from app.features.memories.sealed import Seal
from app.features.memories.store import PostgresMemories
from app.features.moments.allowed import PostgresAllowed
from app.features.moments.models import Moment, Place, Window, expiry_of, now
from app.features.moments.queries import PostgresMoments
from app.features.moments.weekly_store import PostgresWeekly, WeeklyCall
from app.features.reminders.store import PostgresReminders, Reminder
from app.features.thoughts.queries import as_user

from ..conftest import DADI, OM, RIYA

STRANGER = DADI.id


@pytest.fixture
def with_pool(database_url):
    with psycopg.connect(database_url, autocommit=True) as db:
        db.execute("insert into auth.users values (%s), (%s), (%s)", (OM, RIYA, STRANGER))

    def run(work):
        async def go():
            async with make_pool(database_url) as pool:
                await work(pool)

        asyncio.run(go())

    return run


def moment(**fields) -> Moment:
    options = [now() + timedelta(days=day) for day in (1, 2)]
    row = Moment(
        asker_id=OM,
        person_id=DADI.id,
        other_id=RIYA,
        minutes=20,
        way="meet",
        windows=[Window(options[0], options[1])],
        options=options,
        expires_at=expiry_of(options),
    )
    return replace(row, **fields)


def test_a_moment_round_trips_and_is_settled_once(with_pool):
    asked, declined = moment(), moment()

    async def work(pool):
        store = PostgresMoments(pool)
        assert await store.add(asked) is True and await store.add(asked) is False
        assert await store.get(asked.id) == asked
        assert await store.set_join_url(asked.id, "https://x") is None

        # Two phones answer in the same second.
        answers = await asyncio.gather(*(store.agree(asked.id, start) for start in asked.options))
        [agreed] = [answer for answer in answers if answer]
        for user_id, count in ((OM, 1), (RIYA, 1), (STRANGER, 0)):
            assert len(await store.agreed(user_id)) == count
        assert [row.id for row in await store.upcoming()] == [asked.id]
        assert (await store.get(asked.id)).chosen_start == agreed.chosen_start
        assert await store.close(asked.id) is None
        assert (await store.set_join_url(asked.id, "https://x")).join_url == "https://x"

        await store.add(declined)
        assert (await store.close(declined.id)).state == "closed"
        # Only where they said later when they can.
        assert await store.next_round(declined) is None
        reopened = await store.next_round(declined, reopens=True)
        assert (reopened.state, reopened.round) == ("asking", 2)
        assert (await store.close(declined.id)).state == "closed"
        assert await store.agree(declined.id, declined.options[0]) is None

    with_pool(work)


def test_a_meeting_and_its_place_are_kept(with_pool, database_url):
    place = Place("named", "Blue Tokai")
    lunch = moment(way="in_person", minutes=90, place=place)
    home = moment(way="in_person", place=Place("my_home"))

    async def work(pool):
        store = PostgresMoments(pool)
        for one in (lunch, home):
            await store.add(one)
        assert await store.get(lunch.id) == lunch and await store.get(home.id) == home
        # Moving it keeps the place.
        later = [start + timedelta(days=7) for start in lunch.options]
        moved = await store.next_round(replace(lunch, options=later))
        assert (moved.way, moved.place) == ("in_person", place)

    with_pool(work)

    with psycopg.connect(database_url, autocommit=True) as db:
        with pytest.raises(psycopg.errors.CheckViolation):
            db.execute("update moments set way = 'meet' where id = %s", (lunch.id,))
        with pytest.raises(psycopg.errors.CheckViolation):
            db.execute(
                "insert into weekly_calls (owner_id, person_id, minutes, way, moment_id)"
                " values (%s, %s, 90, 'in_person', %s)",
                (OM, DADI.id, lunch.id),
            )


def test_cards_about_a_meeting_round_trip(with_pool):
    place = Place("near", "near the station")
    cards = [
        PlanCard(request=Request(person_id=DADI.id, meeting=place, meal="lunch"), way="in_person"),
        CallCard(person_id=DADI.id, meeting=Place("open")),
        TalkedCard(person_id=DADI.id, way="in_person"),
    ]
    messages = [ChatMessage(owner_id=OM, author="agent", card=card) for card in cards]

    async def work(pool):
        chat = PostgresChat(pool)
        for message in messages:
            await chat.add(message)
            assert await chat.get(OM, message.id) == message

    with_pool(work)


def test_a_new_round_replaces_the_times_once(with_pool):
    asked = moment()

    async def work(pool):
        store = PostgresMoments(pool)
        await store.add(asked)
        later = [start + timedelta(days=7) for start in asked.options]
        new = replace(
            asked,
            options=later,
            refused=asked.options,
            windows=[Window(later[0], later[1])],
            expires_at=expiry_of(later),
        )
        # Two phones say "none of these" in the same second.
        rounds = await asyncio.gather(store.next_round(new), store.next_round(new))
        [saved] = [row for row in rounds if row]
        assert (saved.round, saved.options, saved.refused) == (2, later, asked.options)
        assert saved.windows == new.windows and await store.get(asked.id) == saved

        # A time that was turned down can no longer be agreed.
        assert await store.agree(asked.id, asked.options[0]) is None
        assert (await store.agree(asked.id, later[0])).state == "agreed"
        assert await store.next_round(replace(new, round=2)) is None

        # Moving it gives up the agreed time, but only the one that was seen.
        assert await store.next_round(replace(new, round=2), gives_up=later[1]) is None
        moved = await store.next_round(replace(new, round=2), gives_up=later[0])
        assert (moved.state, moved.round, moved.chosen_start) == ("asking", 3, None)
        assert moved.moved_from == later[0] and moved.join_url is None

        await store.agree(asked.id, later[1])
        stopped = await store.withdraw(asked.id)
        assert (stopped.state, stopped.chosen_start) == ("withdrawn", None)
        assert stopped.moved_from == later[1]
        assert await store.withdraw(asked.id) is None

    with_pool(work)


def test_only_the_server_lets_an_agent_agree(with_pool):
    async def work(pool):
        allowed = PostgresAllowed(pool)
        await allowed.add(RIYA, OM)
        await allowed.add(RIYA, OM)
        assert await allowed.has(RIYA, OM) and not await allowed.has(OM, RIYA)
        for user_id, count in ((RIYA, 1), (OM, 0)):
            async with as_user(pool, user_id) as db:
                rows = await (await db.execute("select * from agent_allowed")).fetchall()
                assert len(rows) == count
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            async with as_user(pool, OM) as db:
                await db.execute("insert into agent_allowed values (%s, %s)", (RIYA, OM))
        await allowed.remove(RIYA, OM)
        assert not await allowed.has(RIYA, OM)

    with_pool(work)


def test_only_the_two_people_can_read_a_moment_and_neither_can_change_it(with_pool):
    asked = moment()

    async def work(pool):
        await PostgresMoments(pool).add(asked)
        for user_id, count in ((OM, 1), (RIYA, 1), (STRANGER, 0)):
            async with as_user(pool, user_id) as db:
                rows = await (await db.execute("select id from moments")).fetchall()
                assert len(rows) == count
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            async with as_user(pool, RIYA) as db:
                await db.execute("update moments set state = 'closed'")

    with_pool(work)


def test_the_chat_round_trips_and_belongs_to_one_person(with_pool):
    plan = PlanCard(
        request=Request(person_id=DADI.id, when=When("sunday", part="evening")), options=[now()]
    )
    mine = ChatMessage(owner_id=OM, author="me", voice_path="a.webm", duration_ms=900)
    answer = ChatMessage(owner_id=OM, author="agent", card=plan)

    async def work(pool):
        chat = PostgresChat(pool)
        assert await chat.add(mine) is True and await chat.add(mine) is False
        await chat.add(answer)
        assert await chat.latest(OM) == [mine, answer]
        assert await chat.latest(OM, since=mine.created_at) == [answer]
        assert await chat.latest(RIYA) == [] and await chat.get(RIYA, mine.id) is None

        await chat.set_words(OM, mine.id, "hello")
        assert (await chat.get(OM, mine.id)).words == "hello"
        done = MomentCard(moment_id=mine.id)
        await chat.set_card(RIYA, answer.id, done)
        assert (await chat.get(OM, answer.id)).card == plan
        await chat.set_card(OM, answer.id, done)
        assert (await chat.get(OM, answer.id)).card == done

        # A forged card could open someone else's voice note, so nobody writes their own.
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            async with as_user(pool, OM) as db:
                await db.execute("update chat_messages set card = null")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            async with as_user(pool, OM) as db:
                await db.execute("select * from ai_spend")

    with_pool(work)


def test_memories_are_encrypted_and_only_their_owner_can_read_them(with_pool, database_url):
    fact = Fact(owner_id=OM, person_id=RIYA, kind="good_time", words="Riya prefers evenings")
    fact = fact.model_copy(update={"when": When(part="evening", not_days=("monday",))})
    newer = fact.model_copy(update={"id": STRANGER, "words": "Riya prefers mornings"})
    key = Fernet.generate_key().decode()

    async def work(pool):
        store = PostgresMemories(pool, Seal(key))
        for _ in range(2):
            await store.save(fact, [])
        assert await store.about(OM) == await store.about(OM, RIYA) == [fact]
        assert await store.get(OM, fact.id) == fact
        assert await store.about(RIYA) == [] and await store.get(RIYA, fact.id) is None
        assert await store.about(OM, STRANGER) == []

        async with as_user(pool, OM) as db:
            sealed = (await (await db.execute("select * from memories")).fetchall())[0]
        assert "evening" not in str(sealed)
        async with as_user(pool, RIYA) as db:
            assert await (await db.execute("select * from memories")).fetchall() == []
        # With another key there is nothing to read, and nothing breaks.
        assert await PostgresMemories(pool, Seal(Fernet.generate_key().decode())).about(OM) == []

        await store.delete(RIYA, fact.id)
        await store.save(newer, [fact.id])
        assert await store.about(OM) == [newer]
        await store.delete(OM, newer.id)
        assert await store.about(OM) == []

    with_pool(work)


def test_a_key_that_makes_no_sense_stops_the_app():
    with pytest.raises(RuntimeError, match="ENCRYPTION_KEY"):
        Seal("too short")
    assert Seal(None).open(Seal(None).close("on my own computer")) == "on my own computer"


def test_a_weekly_call_is_asked_for_once_and_only_its_owner_reads_it(with_pool):
    first, other = moment(), moment()
    weekly = WeeklyCall(OM, DADI.id, 20, "meet", first.id)
    start = now() + timedelta(days=7)

    async def work(pool):
        for one in (first, other):
            await PostgresMoments(pool).add(one)
        store = PostgresWeekly(pool)
        await store.save(weekly)
        assert await store.get(OM, DADI.id) == weekly and await store.everyone() == [weekly]
        # Two servers look at the same second.
        asked = await asyncio.gather(*(store.set_asked_for(weekly, start) for _ in range(2)))
        assert sorted(asked) == [False, True]
        assert (await store.get(OM, DADI.id)).asked_for == start
        # Another one with the same person takes its place, and starts afresh.
        await store.save(replace(weekly, moment_id=other.id, minutes=45))
        [only] = await store.everyone()
        assert (only.moment_id, only.minutes, only.asked_for) == (other.id, 45, None)

        async with as_user(pool, RIYA) as db:
            assert await (await db.execute("select * from weekly_calls")).fetchall() == []
        await store.delete(OM, DADI.id)
        assert await store.get(OM, DADI.id) is None
        assert await store.set_asked_for(only, start) is False

    with_pool(work)


def test_how_often_a_reminder_comes_is_kept(with_pool):
    daily = Reminder(owner_id=OM, what="water the plants", at=now(), repeats="daily")

    async def work(pool):
        store = PostgresReminders(pool)
        await store.save(daily)
        assert await store.get(OM, daily.id) == daily
        await store.save(replace(daily, repeats=None))
        assert (await store.get(OM, daily.id)).repeats is None

    with_pool(work)
