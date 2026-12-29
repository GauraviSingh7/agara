"""The two agents, looking together for a time that suits both people.

Each round looks in both calendars again, and never brings back a time that was turned down. It
ends when a time is agreed, someone stops it, or the days the asker gave run out. Plain code: no
AI ever picks a time. An agent only agrees by itself for someone who has allowed that, or for a film
that both have said they want to watch.
"""

import logging
from dataclasses import replace
from datetime import datetime, timedelta, tzinfo
from uuid import UUID

from app.agent.meeting_times import NOTICE_TO_MEET, at_usual_hours
from app.agent.times import NOTICE, When, span_of, times_to_offer, windows_for
from app.features.chat.inbox import tell
from app.features.chat.models import MomentCard
from app.features.memories.service import about_times, best_first
from app.voice.context import VoiceContext
from app.voice.errors import Refused

from . import service as moments
from .models import Moment, Window, expiry_of, now, overlap, without

log = logging.getLogger("agara.agents")

# Someone who can't do 7 pm rarely can at 7:30, so times close to a "no" are tried last.
AROUND_A_NO = timedelta(hours=1)
# How long a request with no times left waits for the asker to say where else to look.
WAITS = timedelta(days=7)
WEEKS_AHEAD = 4


async def first_look(ctx: VoiceContext, moment: Moment) -> None:
    """The other person's agent compares the times with their calendar, before they need to."""
    asked = [moment.slot(start) for start in moment.options]
    free = await moments.free_for(ctx, moment.other_id, asked, travel=moments.travel_for(moment))
    left = [slot.start for slot in asked if any(_holds(piece, slot) for piece in free)]
    if not left:
        await _look(ctx, moment)
    elif left != moment.options:
        await _propose(ctx, replace(moment, options=left), is_news=False)
    else:
        await _agree_alone(ctx, moment)


async def none_suit(ctx: VoiceContext, moment: Moment) -> Moment:
    """They turned down every time on offer, so both agents look for others."""
    if moment.state != "asking" or not moment.is_open:
        return moment
    return await _look(ctx, replace(moment, refused=[*moment.refused, *moment.options]))


async def look_later(ctx: VoiceContext, moment: Moment) -> Moment:
    """The asker lets them look past the days they first gave, a week at a time."""
    if moment.state != "suggesting" or not moment.is_open:
        return moment
    zone = (await ctx.directory.profile(moment.asker_id)).time_zone
    for _ in range(WEEKS_AHEAD):
        after = max([now(), *(window.end for window in moment.windows)]).astimezone(zone)
        hours = _usual_hours(moment, When(), zone)
        moment = replace(moment, windows=windows_for(hours, moment.minutes, after))
        if options := await _times_for_both(ctx, moment):
            return await _propose(ctx, replace(moment, options=options))
    return await _propose(ctx, replace(moment, options=[]))


async def allow(ctx: VoiceContext, moment: Moment) -> None:
    """From now on their agent may agree with this asker by itself, starting with this request."""
    await ctx.allowed.add(moment.other_id, moment.asker_id)
    await _agree_alone(ctx, moment)


async def ask_me_again(ctx: VoiceContext, moment: Moment) -> None:
    await ctx.allowed.remove(moment.other_id, moment.asker_id)


async def other_times(
    ctx: VoiceContext,
    user_id: UUID,
    moment: Moment,
    wanted: When,
    busy: When,
    here: datetime | None = None,
) -> Moment:
    """The moment as it would be if this person moved it. Nothing changes yet.

    `wanted` is when they would like it instead, and `busy` is when they can't. `here` is now, for
    whoever said so, if that is someone else.
    """
    here = here or now().astimezone((await ctx.directory.profile(user_id)).time_zone)
    is_asker = user_id == moment.asker_id
    refused = moment.refused
    if moment.chosen_start:
        refused = [*refused, moment.chosen_start]
    elif wanted == When() or moment.state == "closed":
        refused = [*refused, *moment.options]
    taken = [span_of(busy, here)] if busy != When() else []
    named = moment.windows
    if wanted != When():
        hours = _usual_hours(moment, wanted, here.tzinfo)
        named = windows_for(hours, moment.minutes, here)
    windows = named if is_asker else moment.windows
    draft = replace(moment, refused=refused, windows=without(windows, taken))
    # Only the one who asked can go outside the days they gave.
    options = await _times_for_both(ctx, replace(draft, windows=overlap(draft.windows, named)))
    if not options and is_asker and wanted == When():
        hours = _usual_hours(moment, When(), here.tzinfo)
        week = without(windows_for(hours, moment.minutes, here), taken)
        draft = replace(draft, windows=week)
        options = await _times_for_both(ctx, draft)
    return replace(draft, options=options)


async def other_length(ctx: VoiceContext, user_id: UUID, moment: Moment, minutes: int) -> Moment:
    """The same call, longer or shorter. It keeps its time where both are free for the rest of it.
    Nothing changes yet."""
    draft = replace(moment, minutes=minutes)
    if not moment.chosen_start:
        return replace(draft, options=await _times_for_both(ctx, draft))
    slot, new_slot = moment.slot(moment.chosen_start), draft.slot(moment.chosen_start)
    # The call itself fills their calendars until then, so only what comes after it counts, and
    # for a meeting the way home after that.
    until = new_slot.end + moments.travel_for(moment)
    extra = [Window(slot.end, until)] if slot.end < new_slot.end else []
    free = extra
    for who in _users(moment):
        if free:
            travel = moments.travel_for(moment)
            free = await moments.free_for(ctx, who, free, kept=travel, ignore=moment.id)
    if free == extra:
        return replace(draft, options=[moment.chosen_start])
    return await other_times(ctx, user_id, draft, When(), When())


async def move(ctx: VoiceContext, moment: Moment, draft: Moment, actor: UUID) -> Moment:
    """Offer the times in `draft` instead. An agreed time is given up, and leaves the calendars."""
    if moment.chosen_start:
        draft = replace(draft, moved_by=actor)
    return await _propose(ctx, draft, gives_up=moment if moment.chosen_start else None)


async def book_now(ctx: VoiceContext, draft: Moment, hours: list[list[Window]]) -> Moment | None:
    """Settle on a time without asking, for two who have both said yes to this already. `hours` are
    the best windows first. None if nothing suits both, and then nobody hears of it."""
    for windows in hours:
        draft = replace(draft, windows=windows)
        if options := await _times_for_both(ctx, draft):
            break
    else:
        return None
    draft = replace(draft, options=options, expires_at=expiry_of(options))
    if not await ctx.moments.add(draft):
        # The other one pressed it a moment ago.
        return await ctx.moments.get(draft.id)
    if agreed := await _take_first(ctx, draft):
        return agreed
    await ctx.moments.close(draft.id)
    return None


async def _look(ctx: VoiceContext, moment: Moment) -> Moment:
    return await _propose(ctx, replace(moment, options=await _times_for_both(ctx, moment)))


async def _times_for_both(ctx: VoiceContext, moment: Moment) -> list[datetime]:
    free = _with_notice(moment)
    person = await ctx.directory.person(moment.asker_id, moment.person_id)
    zones = []
    for user_id in _users(moment):
        free = await moments.free_for(ctx, user_id, free, travel=moments.travel_for(moment))
        zones.append((await ctx.directory.profile(user_id)).time_zone)
    if moment.other_id is None:
        # Someone with no app has no calendar here, but still sleeps at night.
        zones += [person.time_zone] if person else []
    # What the asker once said about them. Only the asker can add to it, or see it.
    known = await about_times(ctx, moment.asker_id, moment.person_id)
    their_zone = person.time_zone if person else zones[0]
    for margin in (AROUND_A_NO, timedelta()):
        refused = [
            Window(slot.start - margin, slot.end + margin)
            for slot in map(moment.slot, moment.refused)
        ]
        for windows, _ in best_first(without(free, refused), known, their_zone):
            if options := times_to_offer(
                windows, moment.minutes, zones, is_meeting=moment.is_meeting
            ):
                return options
    return []


def _with_notice(moment: Moment) -> list[Window]:
    """The parts of its windows that leave time to notice the question, and for a meeting to get
    there. A window only as long as the meeting is an hour they named, and keeps it."""
    length = timedelta(minutes=moment.minutes)
    found = []
    for window in moment.windows:
        is_named = window.end - window.start <= length
        soonest = now() + (NOTICE_TO_MEET if moment.is_meeting and not is_named else NOTICE)
        if window.end > soonest:
            found.append(Window(max(window.start, soonest), window.end))
    return found


def _usual_hours(moment: Moment, wanted: When, zone: tzinfo) -> When:
    """A lunch moved to another day is still a lunch."""
    return at_usual_hours(wanted, moment.windows, zone) if moment.is_meeting else wanted


async def _propose(
    ctx: VoiceContext, moment: Moment, is_news: bool = True, gives_up: Moment | None = None
) -> Moment:
    """Put the new times to the other person, or say that there are none left."""
    options = moment.options
    saved = await ctx.moments.next_round(
        replace(
            moment,
            state="asking" if options else "suggesting",
            expires_at=expiry_of(options) if options else now() + WAITS,
        ),
        gives_up=gives_up and gives_up.chosen_start,
        # They said that none suits, and later when they can.
        reopens=moment.state == "closed",
    )
    if saved is None:
        # Another tap settled it or moved it on a moment ago.
        return await ctx.moments.get(moment.id) or moment
    if gives_up:
        await moments.unbook(ctx, gives_up)
    if agreed := await _agree_alone(ctx, saved):
        return agreed
    if is_news:
        for user_id in _users(saved):
            card = MomentCard(moment_id=saved.id)
            await tell(ctx, user_id, card, saved.id, f"round {saved.round}")
    return saved


async def _agree_alone(ctx: VoiceContext, moment: Moment) -> Moment | None:
    """Their agent takes the first time that still suits both, if they have allowed it to. Never a
    meeting: going somewhere is for the person to say."""
    if moment.is_meeting or moment.other_id is None:
        return None
    if not await ctx.allowed.has(moment.other_id, moment.asker_id):
        return None
    return await _take_first(ctx, moment)


async def _take_first(ctx: VoiceContext, moment: Moment) -> Moment | None:
    for start in await moments.options_now(ctx, moment):
        try:
            # With a calendar that can't be read, only the person themselves can say yes.
            for user_id in (moment.asker_id, moment.other_id):
                await ctx.calendars.free(user_id, [moment.slot(start)])
            return await moments.answer(ctx, moment, start)
        except Refused:
            continue
        except Exception as error:  # noqa: BLE001
            log.error("agent could not agree: %s", type(error).__name__)
            return None
    return None


def _users(moment: Moment) -> list[UUID]:
    return [user_id for user_id in (moment.asker_id, moment.other_id) if user_id]


def _holds(window: Window, slot: Window) -> bool:
    return window.start <= slot.start and slot.end <= window.end
