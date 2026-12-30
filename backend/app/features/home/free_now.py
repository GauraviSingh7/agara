"""A person says they have time for a call. Only a shared opening is shown to the other."""

import logging
from datetime import datetime, timedelta
from uuid import UUID

from app.agent.times import quiet_windows
from app.features.moments.models import Window, now, without
from app.features.moments.service import taken
from app.features.nearby.consent import account_of, account_to_switch_on, has_linked_back
from app.voice.context import VoiceContext
from app.voice.errors import Refused

from .models import FreeNowOut

log = logging.getLogger("agara.free_now")
LIFETIME = timedelta(minutes=30)


async def _until(ctx: VoiceContext, user: UUID, start: datetime) -> datetime | None:
    """Their word is enough without a calendar. A connected calendar must answer."""
    profile = await ctx.directory.profile(user)
    spans = [Window(start, start + LIFETIME)]
    if profile.quiet_hours:
        spans = without(spans, quiet_windows(spans, profile.quiet_hours, profile.time_zone))
    spans = without(spans, await taken(ctx, user))
    if not spans or spans[0].start != start:
        return None
    try:
        free = await ctx.calendars.free(user, spans[:1])
    except Exception as error:  # noqa: BLE001
        log.error("checking availability failed: %s", type(error).__name__)
        return None
    return next((w.end for w in free if w.start <= start < w.end), None)


async def share(ctx: VoiceContext, me: UUID, person_id: UUID) -> None:
    other = await account_to_switch_on(ctx.directory, me, person_id)
    if not await has_linked_back(ctx.directory, me, other):
        raise Refused("You need to be linked with each other first.")
    start = now()
    end = await _until(ctx, me, start)
    if not end:
        raise Refused("I couldn't find a free moment right now.")
    await ctx.offers.share(me, other, start, end)


async def stop(ctx: VoiceContext, me: UUID, person_id: UUID) -> None:
    other = await account_of(ctx.directory, me, person_id)
    if other:
        await ctx.offers.stop(me, other)


async def mine(ctx: VoiceContext, me: UUID) -> list[FreeNowOut]:
    start = now()
    offers = await ctx.offers.mine(me, start)
    if not offers:
        return []
    # A meeting may have been added since either person offered.
    my_end = await _until(ctx, me, start) if any(o.back_until for o in offers.values()) else None
    found = []
    for person in await ctx.directory.people(me):
        other = person.user_id
        if not other or other not in offers or not await has_linked_back(ctx.directory, me, other):
            continue
        offer = offers[other]
        together = None
        if my_end and offer.back_until:
            their_end = await _until(ctx, other, start)
            if their_end:
                together = min(my_end, their_end, offer.until, offer.back_until)
        found.append(FreeNowOut(person_id=person.id, until=offer.until, together_until=together))
    return found
