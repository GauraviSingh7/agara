"""The rules of the board. Everyone you are linked with sees your items, with their stars and
reviews, except those you keep to yourself.

They can say "me too", and never change an item, nor learn who else said so. When two people
unlink, neither sees the other's items any more.
"""

from dataclasses import replace
from uuid import UUID

from app.features.alerts import service as alerts
from app.features.nearby.consent import has_linked_back
from app.voice.context import Person, VoiceContext
from app.voice.errors import NotFound, Refused

from . import watch
from .models import (
    BoardOut,
    ItemIn,
    ItemOut,
    LinkedPerson,
    MeTooOut,
    MineOut,
    TheirsOut,
    WatchOut,
)
from .store import Item

MOST = 500
GONE = "This isn't on the board any more."


async def board(ctx: VoiceContext, me: UUID) -> BoardOut:
    linked = await _linked(ctx, me)
    watches = await watch.booked(ctx, me)
    me_too: dict[UUID, list[Person]] = {}
    for said in await ctx.board.said_to(me):
        if person := linked.get(said.user_id):
            me_too.setdefault(said.item_id, []).append(person)
    mine = {said.item_id for said in await ctx.board.said_by(me)}
    return BoardOut(
        items=[
            MineOut(
                **_shown(item),
                me_too=[
                    MeTooOut(
                        **_named(person).model_dump(),
                        watch=_watch(watches, person.user_id, item),
                    )
                    for person in ([] if item.is_private else me_too.get(item.id, []))
                ],
            )
            for item in await ctx.board.of(me)
        ],
        shared=[
            TheirsOut(
                # A review of something they want to do again is theirs, until they are done.
                **_shown(item if item.state == "done" else replace(item, rating=None, review=None)),
                **_named(linked[item.owner_id]).model_dump(),
                me_too=item.id in mine,
                watch=_watch(watches, item.owner_id, item),
            )
            for item in await ctx.board.open_of(list(linked))
        ],
        linked=[_named(person) for person in linked.values()],
    )


async def add(ctx: VoiceContext, me: UUID, new: ItemIn) -> ItemOut:
    if len(await ctx.board.of(me)) >= MOST:
        raise Refused("Your board is full. Remove something first.")
    item = Item(owner_id=me, **_kept(new))
    await ctx.board.add(item)
    await alerts.put_up(ctx, item)
    return ItemOut(**_shown(item))


async def change(ctx: VoiceContext, me: UUID, item_id: UUID, new: ItemIn) -> ItemOut:
    item = await ctx.board.get(me, item_id)
    was_private = item is not None and item.is_private
    if item is None or not await ctx.board.change(item := replace(item, **_kept(new))):
        raise NotFound(GONE)
    if was_private:
        # Shown to them for the first time. Told once, however often it is switched.
        await alerts.put_up(ctx, item)
    return ItemOut(**_shown(item))


async def remove(ctx: VoiceContext, me: UUID, item_id: UUID) -> None:
    if not await ctx.board.delete(me, item_id):
        raise NotFound(GONE)


async def me_too(ctx: VoiceContext, me: UUID, item_id: UUID, on: bool) -> None:
    """Only for what they can see now."""
    seen = await ctx.board.open_of(list(await _linked(ctx, me)))
    if item_id not in {item.id for item in seen}:
        raise NotFound(GONE)
    await ctx.board.me_too(item_id, me, on)


async def watch_together(ctx: VoiceContext, me: UUID, item_id: UUID, person_id: UUID) -> WatchOut:
    """Book it with someone who wants to see it too. It may be on either one's board, and the one
    whose board it is not on must have said "me too"."""
    linked = await _linked(ctx, me)
    person = next((one for one in linked.values() if one.id == person_id), None)
    if person is None:
        raise NotFound(GONE)
    for owner, other in ((me, person.user_id), (person.user_id, me)):
        item = await ctx.board.get(owner, item_id)
        if item is None or item.is_private:
            continue
        if item.kind != "film" or item.state != "want":
            raise Refused("Only a film you both still want to watch can be watched together.")
        if any((m.item_id, m.user_id) == (item_id, other) for m in await ctx.board.said_to(owner)):
            return await watch.book(ctx, me, person, item)
    raise NotFound(GONE)


async def _linked(ctx: VoiceContext, me: UUID) -> dict[UUID, Person]:
    """Everyone linked with this person, by their account. Both have to have the other."""
    return {
        person.user_id: person
        for person in await ctx.directory.people(me)
        if person.user_id not in (None, me)
        and await has_linked_back(ctx.directory, me, person.user_id)
    }


def _named(person: Person) -> LinkedPerson:
    return LinkedPerson(person_id=person.id, nickname=person.nickname)


def _watch(watches: watch.Watches, other: UUID, item: Item) -> WatchOut | None:
    return watches.get((other, watch.key_of(item.title))) if item.kind == "film" else None


def _kept(new: ItemIn) -> dict:
    return new.model_dump() | {
        "byline": new.byline or None,
        "review": new.review or None,
        "dedicated_to": new.dedicated_to or None,
    }


def _shown(item: Item) -> dict:
    return {name: getattr(item, name) for name in ItemOut.model_fields}
