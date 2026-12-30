"""The rules for someone's circle: who is in it, and what they are called."""

from dataclasses import replace
from uuid import UUID

from app.agent.names import is_name
from app.features.chat.recall import with_a_call
from app.features.memories import service as memories
from app.features.reminders.mine import remove as remove_reminder
from app.voice.context import Directory, Person, Profile, VoiceContext
from app.voice.errors import NotFound, Refused
from app.voice.languages import NAMES
from app.voice.phone import international

from .models import Added, PersonIn
from .queries import PeopleStore

LONGEST_NAME = 40
# The names go to the AI with every sentence, so there is an end to them.
MOST_PEOPLE = 100


class Circle:
    """The people someone added, after the made-up ones that the demo starts with."""

    def __init__(self, store: PeopleStore, made_up: Directory):
        self._store, self._made_up = store, made_up

    async def person(self, owner_id: UUID, person_id: UUID) -> Person | None:
        if added := await self._store.get(owner_id, person_id):
            return added.as_person()
        return await self._made_up.person(owner_id, person_id)

    async def people(self, owner_id: UUID) -> list[Person]:
        added = [row.as_person() for row in await self._store.all(owner_id)]
        return [*await self._made_up.people(owner_id), *added]

    async def profile(self, owner_id: UUID) -> Profile:
        return await self._made_up.profile(owner_id)


async def add(ctx: VoiceContext, store: PeopleStore, owner_id: UUID, new: PersonIn) -> Added:
    if len(await store.all(owner_id)) >= MOST_PEOPLE:
        raise Refused(f"You can have up to {MOST_PEOPLE} people.")
    person = Added(owner_id=owner_id, **await _checked(ctx, owner_id, new, None))
    await store.save(person)
    return person


async def change(
    ctx: VoiceContext, store: PeopleStore, owner_id: UUID, person_id: UUID, new: PersonIn
) -> Added:
    before = await own(store, owner_id, person_id)
    person = replace(before, **await _checked(ctx, owner_id, new, person_id))
    await store.save(person)
    return person


async def check_no_call(
    ctx: VoiceContext, store: PeopleStore, owner_id: UUID, person_id: UUID
) -> None:
    person = await own(store, owner_id, person_id)
    if person_id in await with_a_call(ctx, owner_id):
        raise Refused(f"You have a call with {person.nickname}. Cancel it first.")


async def remove(ctx: VoiceContext, store: PeopleStore, owner_id: UUID, person_id: UUID) -> None:
    """Take them out, with what the agent remembers about them."""
    await check_no_call(ctx, store, owner_id, person_id)
    await ctx.weekly.delete(owner_id, person_id)
    for fact in await ctx.memories.about(owner_id, person_id) if ctx.memories else []:
        await memories.forget(ctx, owner_id, fact.id)
    for reminder in await ctx.reminders.open(owner_id):
        if reminder.person_id == person_id:
            await remove_reminder(ctx, owner_id, reminder.id)
    await store.delete(owner_id, person_id)


async def own(store: PeopleStore, owner_id: UUID, person_id: UUID) -> Added:
    """Someone in this owner's circle, and nobody else's."""
    person = await store.get(owner_id, person_id)
    if person is None:
        raise NotFound("We can't find that person.")
    return person


async def _checked(
    ctx: VoiceContext, owner_id: UUID, new: PersonIn, person_id: UUID | None
) -> dict:
    nickname = " ".join(
        "".join(char if char.isprintable() else " " for char in new.nickname).split()
    )
    if not any(char.isalpha() for char in nickname):
        raise Refused("Write the name you call them by.")
    if len(nickname) > LONGEST_NAME:
        raise Refused(f"Names can have up to {LONGEST_NAME} letters.")
    for other in await ctx.directory.people(owner_id):
        # The agent could not tell them apart, and would have to ask each time.
        if other.id != person_id and (
            is_name(nickname, other.nickname) or is_name(other.nickname, nickname)
        ):
            raise Refused(
                f"That sounds the same as {other.nickname}, who is already here."
                " Add something to tell them apart."
            )
    if new.language not in NAMES:
        raise Refused("Choose a language from the list.")
    phone = None
    if new.phone and new.phone.strip():
        phone = international(new.phone)
        if phone is None:
            raise Refused("Write the number with its country code, such as +91 98765 43210.")
    return new.model_dump() | {"nickname": nickname, "phone": phone}
