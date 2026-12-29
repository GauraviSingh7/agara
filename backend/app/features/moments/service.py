"""The rules for a request to talk. Dadi's page, both chats and both agents all come here."""

import logging
import re
from dataclasses import replace
from datetime import datetime, timedelta
from uuid import UUID, uuid5

from app.agent.times import quiet_windows
from app.features.alerts.service import call_changed, news
from app.features.chat.inbox import message_of, tell
from app.features.chat.models import MomentCard
from app.features.suggestions.offered import offered_for
from app.voice.context import VoiceContext
from app.voice.errors import NotFound, Refused

from .models import TRAVEL, Moment, Place, Window, without

log = logging.getLogger("agara.moments")

_MEET_LINK = re.compile(r"https://meet\.google\.com/[a-z]{3,4}-[a-z]{4}-[a-z]{3,4}")


async def ask(ctx: VoiceContext, moment: Moment) -> None:
    """Put the question to the other person. Someone with no app gets it by link instead."""
    is_new = await ctx.moments.add(moment)
    if moment.other_id is None:
        return
    await tell(ctx, moment.other_id, MomentCard(moment_id=moment.id), moment.id, "asked")
    if is_new:
        for hook in ctx.on_ask:
            try:
                await hook(moment)
            except Exception as error:  # noqa: BLE001
                # They still have the times in their chat, and can tap one themselves.
                log.error("ask hook failed: %s", type(error).__name__)


async def get(ctx: VoiceContext, user_id: UUID, moment_id: UUID) -> Moment:
    """A moment, only for one of its two people."""
    moment = await ctx.moments.get(moment_id)
    if moment is None or user_id not in (moment.asker_id, moment.other_id):
        raise NotFound("We can't find that request.")
    return moment


async def taken(
    ctx: VoiceContext, user_id: UUID, travel: timedelta = timedelta(), ignore: UUID | None = None
) -> list[Window]:
    """What this person has already agreed to, whether or not a calendar is connected.

    A meeting keeps `TRAVEL` free on both sides. `travel` is what the asker already keeps free
    themselves, so that two meetings are not kept apart twice over.
    """
    busy = []
    for m in await ctx.moments.agreed(user_id):
        if m.id == ignore:
            continue
        margin = max(TRAVEL - travel, timedelta()) if m.is_meeting else timedelta()
        end = m.chosen_start + timedelta(minutes=m.minutes)
        busy.append(Window(m.chosen_start - margin, end + margin))
    return busy


async def free_for(
    ctx: VoiceContext,
    user_id: UUID,
    windows: list[Window],
    keeps_quiet: bool = True,
    travel: timedelta = timedelta(),
    kept: timedelta | None = None,
    ignore: UUID | None = None,
) -> list[Window]:
    """The parts of these windows that suit one person: their calendar, their calls and, unless
    they asked for that exact time, their quiet hours. With `travel`, for a meeting, each part also
    has that much free before and after it.

    For making an agreed one longer: `ignore` is that one, and `kept` is the travel the windows
    already hold, where it is not to be added here."""
    around = [Window(w.start - travel, w.end + travel) for w in windows]
    try:
        free = await ctx.calendars.free(user_id, around)
    except Exception as error:  # noqa: BLE001
        # A person sees the times before anything is settled, and it is checked again then.
        log.error("calendar check failed: %s", type(error).__name__)
        free = around
    kept = travel if kept is None else kept
    free = without(free, await taken(ctx, user_id, kept, ignore))
    free = [Window(w.start + travel, w.end - travel) for w in free]
    free = [w for w in free if w.start < w.end]
    profile = await ctx.directory.profile(user_id)
    if profile.quiet_hours and keeps_quiet:
        free = without(free, quiet_windows(free, profile.quiet_hours, profile.time_zone))
    return free


async def options_now(ctx: VoiceContext, moment: Moment) -> list[datetime]:
    """The times that can still be chosen: not passed, and not taken by another call since."""
    if not moment.is_open:
        return []
    travel = travel_for(moment)
    busy = await taken(ctx, moment.asker_id, travel)
    if moment.other_id:
        busy += await taken(ctx, moment.other_id, travel)
    slots = map(moment.slot, moment.options_left)
    return [
        slot.start
        for slot in slots
        if without([_with_travel(slot, travel)], busy) == [_with_travel(slot, travel)]
    ]


def travel_for(moment: Moment) -> timedelta:
    """How long to keep free on each side of it."""
    return TRAVEL if moment.is_meeting else timedelta()


def _with_travel(slot: Window, travel: timedelta) -> Window:
    return Window(slot.start - travel, slot.end + travel)


async def answer(
    ctx: VoiceContext,
    moment: Moment,
    start: datetime | None,
    at_place: tuple[Place, int] | None = None,
) -> Moment:
    """The other person chose a time, or None because none of them suits.

    The first answer counts. A second one, from another tap or another phone, changes nothing
    and shows what was settled. `at_place` is the place and length picked with the time.
    """
    if not moment.is_open:
        return moment
    # Here, so that no way of answering goes behind the back of places that are on offer: not a
    # tap on a time, not a typed "yes" and not an agent.
    if start and await offered_for(ctx, moment):
        raise Refused("Choose one of the places first, on the card with the places.")
    if at_place:
        # Checked as it would be, and only saved if it is agreed.
        moment = replace(moment, place=at_place[0], minutes=at_place[1])
    if start is None:
        settled = await ctx.moments.close(moment.id)
    elif start in await options_now(ctx, moment) and await _is_still_free(ctx, moment, start):
        settled = await ctx.moments.agree(moment.id, start, at_place)
    else:
        raise Refused("That time is no longer free. Please pick another one.")
    if settled is None:
        return await ctx.moments.get(moment.id) or moment
    if settled.state == "agreed":
        settled = await _book(ctx, settled)
    # A call that was moved is agreed a second time, and they hear of that too.
    event = f"{settled.state} {settled.round}"
    for user_id in {settled.asker_id, settled.other_id} - {None}:
        await tell(ctx, user_id, MomentCard(moment_id=settled.id), settled.id, event)
    if settled.state == "agreed":
        about = uuid5(settled.id, event)
        if settled.moved_by:
            await call_changed(ctx, settled, settled.moved_by, "moved", about, event)
        # The one who asked hears the yes. If the other one moved it, they have just heard that.
        if settled.moved_by is None or settled.moved_by == settled.asker_id:
            card = message_of(settled.id, event, settled.asker_id)
            await news(ctx, settled.asker_id, settled.person_id, "agreed", about, card)
    return settled


async def withdraw(ctx: VoiceContext, moment: Moment, actor: UUID | None = None) -> Moment:
    """Either of the two calls it off, whether or not a time was agreed."""
    stopped = await ctx.moments.withdraw(moment.id)
    if stopped is None:
        return await ctx.moments.get(moment.id) or moment
    if moment.state == "agreed":
        await unbook(ctx, moment)
    for user_id in {stopped.asker_id, stopped.other_id} - {None}:
        await tell(ctx, user_id, MomentCard(moment_id=stopped.id), stopped.id, "withdrawn")
    if actor is not None:
        await call_changed(ctx, stopped, actor, "cancelled", stopped.id, "withdrawn")
    return stopped


async def put_back(ctx: VoiceContext, user_id: UUID, moment: Moment) -> None:
    """They deleted it in their calendar by mistake. The call stands, whether or not this works."""
    try:
        await ctx.calendars.put_back(user_id, moment)
    except Exception as error:  # noqa: BLE001
        log.error("putting a call back failed: %s", type(error).__name__)


async def unbook(ctx: VoiceContext, moment: Moment) -> None:
    """Take an agreed call out of the calendars. `moment` is as it was while it was agreed."""
    try:
        await ctx.calendars.cancel(moment)
    except Exception as error:  # noqa: BLE001
        log.error("unbooking failed: %s", type(error).__name__)


async def _is_still_free(ctx: VoiceContext, moment: Moment, start: datetime) -> bool:
    """Look at both calendars once more, as hours may have passed since the times were offered."""
    call = [_with_travel(moment.slot(start), travel_for(moment))]
    for user_id in {moment.asker_id, moment.other_id} - {None}:
        try:
            if await ctx.calendars.free(user_id, call) != call:
                return False
        except Exception as error:  # noqa: BLE001
            # They have both said yes to this time, so a calendar that is down is no reason to stop.
            log.error("calendar check failed: %s", type(error).__name__)
    return True


async def _book(ctx: VoiceContext, moment: Moment) -> Moment:
    """Add it to the calendars. The two have agreed, whether or not that works."""
    try:
        url = await ctx.calendars.book(moment)
    except Exception as error:  # noqa: BLE001
        log.error("booking failed: %s", type(error).__name__)
        return moment
    return (url and await ctx.moments.set_join_url(moment.id, url)) or moment


async def add_meet_link(ctx: VoiceContext, moment: Moment, url: str) -> Moment:
    """For someone with no calendar connected, who made the link themselves."""
    if moment.is_meeting:
        raise Refused("You are meeting in person, so there is no link to add.")
    # The other person will tap this, so it can only ever lead to Google Meet.
    found = _MEET_LINK.search(url.strip())
    if not found:
        raise Refused("Paste a link that starts with https://meet.google.com/")
    changed = await ctx.moments.set_join_url(moment.id, found[0])
    if changed is None:
        raise Refused("Agree on a time first.")
    return changed
