"""Keeps what someone says about a person, and looks for times that fit it."""

from collections.abc import Iterator
from datetime import datetime, tzinfo
from uuid import UUID, uuid5

from app.agent.repeats import birthday_in
from app.agent.times import REMIND_AT, usual_windows
from app.features.moments.models import Window, overlap, without
from app.features.reminders.mine import stop
from app.features.reminders.store import Reminder
from app.voice.context import VoiceContext

from .models import Fact


async def keep(ctx: VoiceContext, fact: Fact) -> bool:
    """True if it took the place of something they said before."""
    earlier = await ctx.memories.about(fact.owner_id, fact.person_id)
    replaces = [old.id for old in earlier if old.id != fact.id and _replaces(fact, old)]
    await ctx.memories.save(fact, replaces)
    return bool(replaces)


async def remind_of_birthday(ctx: VoiceContext, fact: Fact, here: datetime) -> None:
    """In the morning of that day, every year. It goes when the memory does."""
    day = birthday_in(fact.words, here.date()) if fact.kind == "note" else None
    if day:
        at = datetime.combine(day, REMIND_AT["morning"], here.tzinfo)
        await ctx.reminders.save(
            Reminder(
                id=uuid5(fact.id, "birthday"),
                owner_id=fact.owner_id,
                what=fact.words,
                at=at,
                repeats="yearly",
            )
        )


async def next_birthday(ctx: VoiceContext, fact: Fact) -> datetime | None:
    """When they are reminded of it next."""
    coming = [r for r in await ctx.reminders.open(fact.owner_id) if _is_for(r, fact)]
    return next((r.at for r in coming if r.state == "pending"), None)


async def forget(ctx: VoiceContext, owner_id: UUID, fact_id: UUID) -> None:
    """Gone for good, with its reminders. Forgetting it twice is fine."""
    fact = ctx.memories and await ctx.memories.get(owner_id, fact_id)
    if not fact:
        return
    if fact.kind == "note":
        await stop(ctx, owner_id, fact.words, "yearly")
    await ctx.memories.delete(owner_id, fact_id)


def _is_for(reminder: Reminder, fact: Fact) -> bool:
    return fact.kind == "note" and (reminder.what, reminder.repeats) == (fact.words, "yearly")


def _replaces(new: Fact, old: Fact) -> bool:
    if "note" in (new.kind, old.kind):
        return new.kind == old.kind and new.words.casefold() == old.words.casefold()
    # Someone has one favourite time, and any number of hours that don't suit them.
    return new.when == old.when or new.kind == old.kind == "good_time"


async def about_times(ctx: VoiceContext, owner_id: UUID, person_id: UUID) -> list[Fact]:
    if ctx.memories is None:
        return []
    return [f for f in await ctx.memories.about(owner_id, person_id) if f.kind != "note"]


def best_first(
    free: list[Window], facts: list[Fact], zone: tzinfo
) -> Iterator[tuple[list[Window], list[UUID]]]:
    """The free time that fits what is known about someone, then more and more of the rest, each
    with the facts it fits. A habit never stands in the way of finding a time at all."""
    likes = [fact for fact in facts if fact.kind == "good_time"]
    avoids = [fact for fact in facts if fact.kind == "bad_time"]
    calm, used = free, []
    for fact in avoids:
        left = without(calm, usual_windows(fact.when, free, zone))
        if left != calm:
            calm, used = left, [*used, fact.id]
    if likes:
        liked = [window for fact in likes for window in usual_windows(fact.when, free, zone)]
        yield overlap(calm, liked), [*(fact.id for fact in likes), *used]
    if used:
        yield calm, used
    yield free, []
