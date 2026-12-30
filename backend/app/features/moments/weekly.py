"""A call every week. Once this week's is over, the asker's agent asks for the next one.

Nobody is signed up for anything: the other person answers each week, and can say "not this time".
Someone with no app only gets a link that the asker sends, so the asker sees a plan to say yes to.
"""

import logging
from datetime import datetime, time, timedelta
from uuid import uuid5

from app.agent.repeats import next_time
from app.agent.times import DAY_ENDS, DAY_STARTS, When, times_to_offer
from app.agent.understand import Request
from app.features.alerts.service import news
from app.features.chat.inbox import message_of, tell
from app.features.chat.models import NoTimesCard, PlanCard
from app.voice.context import Person, VoiceContext

from . import service as moments
from .models import Moment, Window, expiry_of, now
from .weekly_store import WeeklyCall

log = logging.getLogger("agara.weekly")


async def start(ctx: VoiceContext, moment: Moment) -> None:
    await ctx.weekly.save(
        WeeklyCall(
            owner_id=moment.asker_id,
            person_id=moment.person_id,
            minutes=moment.minutes,
            way=moment.way,
            moment_id=moment.id,
        )
    )


async def is_weekly(ctx: VoiceContext, moment: Moment) -> bool:
    return await ctx.weekly.get(moment.asker_id, moment.person_id) is not None


async def stop(ctx: VoiceContext, moment: Moment) -> None:
    """Either of the two. This week's call stays, if there is one."""
    await ctx.weekly.delete(moment.asker_id, moment.person_id)


async def ask_for_next_week(ctx: VoiceContext) -> None:
    for weekly in await ctx.weekly.everyone():
        try:
            await _ask_again(ctx, weekly)
        except Exception as error:  # noqa: BLE001
            # Such as a database that is restarting. The next round tries again.
            log.error("asking for next week failed: %s", type(error).__name__)


async def _ask_again(ctx: VoiceContext, weekly: WeeklyCall) -> None:
    first = await ctx.moments.get(weekly.moment_id)
    person = await ctx.directory.person(weekly.owner_id, weekly.person_id)
    if first is None or person is None:
        # They are not in the circle any more.
        await ctx.weekly.delete(weekly.owner_id, weekly.person_id)
        return
    last = weekly.asked_for or first.chosen_start or first.moved_from or first.options[0]
    if weekly.asked_for:
        ends = [last]
    elif first.chosen_start:
        # Agreed: the other times it offered no longer count. Said on a Sunday, "every Sunday" also
        # offers next Sunday, and waiting for that would skip a week.
        ends = [first.chosen_start]
    else:
        # It was moved, or still waits for an answer. Once declined, its times are not on offer.
        ends = [last, *(first.options_left if first.is_open else [])]
    if max(ends) + timedelta(minutes=weekly.minutes) > now():
        return
    zone = (await ctx.directory.profile(weekly.owner_id)).time_zone
    coming = next_time(last, "weekly", zone, after=now())
    # First of all, so that a crash or a second server never asks twice.
    if await ctx.weekly.set_asked_for(weekly, coming):
        await _ask(ctx, weekly, person, coming.astimezone(zone))


async def _ask(ctx: VoiceContext, weekly: WeeklyCall, person: Person, coming: datetime) -> None:
    me, event = weekly.owner_id, f"week of {coming.date()}"
    # The same hour, or else another time on that day.
    slot = Window(coming, coming + timedelta(minutes=weekly.minutes))
    day = Window(_at(coming, DAY_STARTS), _at(coming, DAY_ENDS))
    zones = [coming.tzinfo, person.time_zone]
    options = (
        [coming] if await moments.free_for(ctx, me, [slot], keeps_quiet=False) == [slot] else []
    )
    options = options or times_to_offer(
        await moments.free_for(ctx, me, [day]), weekly.minutes, zones
    )
    request = Request(
        person_id=person.id,
        minutes=weekly.minutes,
        by="video" if weekly.way == "meet" else "phone",
        when=When(on=coming.date(), at=coming.time() if options == [coming] else None),
    )
    # Someone without the app is asked from their own card, which the bell opens.
    has_card = person.user_id is None or not options
    card = message_of(weekly.moment_id, event, me) if has_card else None
    await news(ctx, me, person.id, "weekly", uuid5(weekly.moment_id, event), card)
    if not options:
        await tell(ctx, me, NoTimesCard(request=request), weekly.moment_id, event)
    elif person.user_id is None:
        card = PlanCard(request=request, options=options, way=weekly.way, is_again_this_week=True)
        await tell(ctx, me, card, weekly.moment_id, event)
    else:
        moment = Moment(
            id=uuid5(weekly.moment_id, event),
            asker_id=me,
            person_id=person.id,
            other_id=person.user_id,
            minutes=weekly.minutes,
            way=weekly.way,
            windows=[day],
            options=options,
            expires_at=expiry_of(options),
        )
        await moments.ask(ctx, moment)


def _at(day: datetime, clock: time) -> datetime:
    return datetime.combine(day.date(), clock, day.tzinfo)
