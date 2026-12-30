"""Each look at the database is a trip there and back, so the same thing is asked for once."""

import asyncio
from uuid import uuid4

import pytest

from app.db import pool as pools
from app.voice.context import Person, ReadOnce
from app.voice.errors import NotFound


class Counting:
    def __init__(self, people):
        self.asked, self._people = [], people

    async def people(self, owner_id):
        self.asked.append("people")
        await asyncio.sleep(0)
        return self._people

    async def person(self, owner_id, person_id):
        self.asked.append("person")
        return None

    async def profile(self, owner_id):
        self.asked.append("profile")
        raise NotFound("We can't find that account.")


async def test_people_are_read_once_even_side_by_side():
    om, me = Person(uuid4(), "Om", "en-IN"), uuid4()
    inner = Counting([om])
    directory = ReadOnce(inner)
    assert await asyncio.gather(*(directory.person(me, om.id) for _ in range(5))) == [om] * 5
    assert await directory.people(me) == [om]
    assert inner.asked == ["people"]

    # Someone who is gone is asked for once too.
    gone = uuid4()
    assert [await directory.person(me, gone) for _ in range(2)] == [None, None]
    assert inner.asked == ["people", "person"]


async def test_one_owner_never_gets_the_people_of_another():
    om, riya = uuid4(), uuid4()
    theirs = {om: [Person(uuid4(), "Dadi", "hi-IN")], riya: [Person(uuid4(), "Nana", "hi-IN")]}

    class Two(Counting):
        async def people(self, owner_id):
            return theirs[owner_id]

    directory = ReadOnce(Two([]))
    assert await directory.people(om) == theirs[om]
    assert await directory.people(riya) == theirs[riya]
    assert await directory.person(riya, theirs[om][0].id) is None


async def test_a_failure_is_not_remembered():
    inner = Counting([])
    directory = ReadOnce(inner)
    for _ in range(2):
        with pytest.raises(NotFound):
            await directory.profile(uuid4())
    assert inner.asked == ["profile", "profile"]


async def test_a_connection_is_checked_again_after_it_was_idle(monkeypatch):
    checked = []

    async def check(connection):
        checked.append(connection)

    class Used:
        last_used = 0.0

    monkeypatch.setattr(pools.AsyncConnectionPool, "check_connection", staticmethod(check))
    connection = Used()
    await pools._check(connection)
    await pools._note_use(connection)
    await pools._check(connection)
    assert len(checked) == 1
    connection.last_used -= pools.TRUSTED_SECONDS + 1
    await pools._check(connection)
    assert len(checked) == 2
