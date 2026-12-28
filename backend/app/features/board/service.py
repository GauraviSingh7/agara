"""The rules of the board. Everyone you are linked with sees your items, with their stars and
reviews, except those you keep to yourself.

They can say "me too", and never change an item, nor learn who else said so. When two people
unlink, neither sees the other's items any more.
"""

from dataclasses import replace
from uuid import UUID

from app.features.nearby.consent import has_linked_back
from app.voice.context import Person, VoiceContext
from app.voice.errors import NotFound, Refused

from .models import BoardOut, ItemIn, ItemOut, LinkedPerson, MineOut, TheirsOut
from .store import Item

MOST = 500
GONE = "This isn't on the board any more."


async def board(ctx: VoiceContext, me: UUID) -> BoardOut:
    linked = await _linked(ctx, me)
    me_too: dict[UUID, list[LinkedPerson]] = {}
    for said in await ctx.board.said_to(me):
        if person := linked.get(said.user_id):
            me_too.setdefault(said.item_id, []).append(_named(person))
    mine = {said.item_id for said in await ctx.board.said_by(me)}
    return BoardOut(
        items=[
            MineOut(**_shown(item), me_too=[] if item.is_private else me_too.get(item.id, []))
            for item in await ctx.board.of(me)
        ],
        shared=[
            TheirsOut(
                # A review of something they want to do again is theirs, until they are done.
                **_shown(item if item.state == "done" else replace(item, rating=None, review=None)),
                **_named(linked[item.owner_id]).model_dump(),
                me_too=item.id in mine,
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
    return ItemOut(**_shown(item))


async def change(ctx: VoiceContext, me: UUID, item_id: UUID, new: ItemIn) -> ItemOut:
    item = await ctx.board.get(me, item_id)
    if item is None or not await ctx.board.change(item := replace(item, **_kept(new))):
        raise NotFound(GONE)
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


def _kept(new: ItemIn) -> dict:
    return new.model_dump() | {
        "byline": new.byline or None,
        "review": new.review or None,
        "dedicated_to": new.dedicated_to or None,
    }


def _shown(item: Item) -> dict:
    return {name: getattr(item, name) for name in ItemOut.model_fields}
