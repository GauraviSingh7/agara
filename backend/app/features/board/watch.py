"""Watching a film together on Google Meet. Both have said that they want to see it, so nobody is
asked again: the agent books the first evening that suits both, and both get the link at once.
Either of them can still move it or call it off in the chat, like any other call.
"""

from datetime import time
from itertools import count
from uuid import UUID, uuid5

from app.agent.times import When, windows_for
from app.features.moments import agents
from app.features.moments.models import Moment, expiry_of, now
from app.voice.context import Person, VoiceContext
from app.voice.errors import Refused

from .models import WatchOut
from .store import Item

# We don't know how long a film is. Most Hindi films fit, with a little time to say hello.
MINUTES = 150
# Evenings first, and then any time of day.
HOURS = (When(after=time(17)), When())

Watches = dict[tuple[UUID, str], WatchOut]


async def booked(ctx: VoiceContext, me: UUID) -> Watches:
    """What this person is about to watch, by who with and `key_of` the film."""
    return {
        (_other(moment, me), key_of(moment.watching)): _shown(moment)
        for moment in await ctx.moments.agreed(me)
        if moment.watching and moment.is_ahead
    }


async def book(ctx: VoiceContext, me: UUID, person: Person, item: Item) -> WatchOut:
    """`person` is linked with `me`, and both want to see it. Asking twice books it once."""
    pair = sorted((me, person.user_id))
    for attempt in count():
        # The same for both of them, so that two taps at once, or one from each, meet here.
        moment_id = uuid5(pair[0], f"watch {pair[1]} {key_of(item.title)} {attempt}")
        before = await ctx.moments.get(moment_id)
        if before is None:
            break
        if before.is_ahead:
            return _settled(before)
    here = now().astimezone((await ctx.directory.profile(me)).time_zone)
    draft = Moment(
        id=moment_id,
        asker_id=me,
        person_id=person.id,
        other_id=person.user_id,
        minutes=MINUTES,
        way="meet",
        watching=item.title,
        windows=[],
        options=[],
        expires_at=expiry_of([here]),
    )
    moment = await agents.book_now(ctx, draft, [windows_for(when, MINUTES, here) for when in HOURS])
    if moment is None:
        raise Refused(
            "Your agent couldn't find a time this week that suits you both."
            " Ask in the chat for another day."
        )
    return _settled(moment)


def key_of(title: str) -> str:
    """Each may have the film on their own board, typed a little differently."""
    return " ".join(title.casefold().split())


def _settled(moment: Moment) -> WatchOut:
    if moment.state != "agreed":
        raise Refused("You two are already choosing a time for this. It is in your chat.")
    return _shown(moment)


def _shown(moment: Moment) -> WatchOut:
    return WatchOut(start=moment.chosen_start, join_url=moment.join_url)


def _other(moment: Moment, me: UUID) -> UUID | None:
    return moment.other_id if moment.asker_id == me else moment.asker_id
