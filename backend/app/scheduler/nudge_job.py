"""
The 15-minute nudge job (SRS flow A, step 1).

`run_for_user(user_id, now)` is the pure tick body: fire due reminders, pick at
most one person, record a Nudge. `nudge_into_chat` runs it for someone's real
circle and puts the pick into their chat as a CallCard.
"""
from __future__ import annotations

import logging
from datetime import datetime, time, timedelta, tzinfo
from typing import Any
from uuid import UUID
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.calendar.freebusy import get_calendar_client
from app.calendar.slots import FreeSlot
from app.core.config import get_settings
from app.core.matching import contains_now, filter_min_length
from app.core.rhythm import PersonRhythm
from app.core.time_utils import is_quiet
from app.features.auth.models import Account
from app.features.calls import talks
from app.features.chat.inbox import tell
from app.features.chat.meetings import USUAL_MINUTES
from app.features.chat.models import CallCard
from app.features.moments.models import Window
from app.features.nudges import queries as nudge_queries
from app.features.nudges import service as nudges
from app.features.reminders import service as reminders
from app.features.reminders.mine import deliver
from app.scheduler.people_provider import get_people_provider
from app.voice.context import VoiceContext

log = logging.getLogger("agara.nudges")


# The one line a nudge gives. No guilt, and never how long it has been (per the plan).
REASON = "a good moment to call"
LOOKS_AHEAD = timedelta(hours=1)


async def run_for_user(
    user_id: UUID,
    now: datetime,
    people: list[PersonRhythm] | None = None,
    quiet: tuple[time, time] | None = None,
    free: list[FreeSlot] | None = None,
) -> dict[str, Any]:
    """`now` is on the user's own clock: their free hours, quiet hours and day all read it."""
    settings = get_settings()
    if free is None:
        free = get_calendar_client().get_free_slots(user_id, now, now + LOOKS_AHEAD).slots

    fired = await reminders.fire_due_reminders(user_id, free, now)

    if people is None:
        people = get_people_provider().for_user(user_id, now)
    enriched: list[PersonRhythm] = []
    for p in people:
        stored = await nudge_queries.store().last_for(user_id, p.person_id)
        last_nudged = stored if stored is not None else p.last_nudged
        enriched.append(p.model_copy(update={"last_nudged": last_nudged}))
    nudge = None
    sent_today = await nudge_queries.store().unasked_on_day(user_id, now)
    if sent_today < settings.daily_nudge_limit:
        pick = nudges.pick_one(enriched, free, now, quiet)
        if pick is not None:
            nudge = await nudges.create_nudge(
                user_id, pick, reason=REASON, now=now,
                nudge_id=nudges.daily_id(user_id, now, sent_today),
            )

    return {
        "user_id": str(user_id),
        "now": now.isoformat(),
        "reminders_fired": [str(x) for x in fired],
        "nudge_id": str(nudge.id) if nudge else None,
        "picked_person": nudge.person_name if nudge else None,
        "picked_person_id": str(nudge.person_id) if nudge else None,
    }


def _zone_of(account: Account) -> tzinfo:
    try:
        return ZoneInfo(account.time_zone)
    except (ZoneInfoNotFoundError, ValueError):
        log.warning("unknown time zone for a user, using the default")
        return get_settings().tz


async def nudge_into_chat(ctx: VoiceContext, account: Account, now: datetime) -> dict[str, Any]:
    """Pick from the user's own circle, so the card can show who it is, at a time that suits
    the quiet hours and time zone they chose when setting up."""
    user_id = account.user_id
    now = now.astimezone(_zone_of(account))
    # Their real calendar. Without one connected, only their quiet hours count.
    windows = await ctx.calendars.free(user_id, [Window(now, now + LOOKS_AHEAD)])
    # A gap between two meetings is no time to call anyone.
    slots = [FreeSlot(start=window.start, end=window.end) for window in windows]
    free = filter_min_length(slots, USUAL_MINUTES)
    quiet = (account.quiet_from, account.quiet_until)
    if not is_quiet(now, *quiet) and contains_now(free, now):
        waiting = await ctx.reminders.waiting_for_free_time(user_id)
        if waiting:
            # What they asked for comes before a suggestion and doesn't use up the day's pick.
            await deliver(ctx, waiting)
            result = await run_for_user(user_id, now, [], quiet=quiet, free=free)
            result["reminders_fired"].extend(str(r.id) for r in waiting)
            return result
    people = [
        PersonRhythm(
            person_id=p.id,
            name=p.nickname,
            rhythm=p.rhythm,
            # From "Yes" to "Did you two talk?".
            last_talked=await talks.store().last_talked(user_id, p.id),
        )
        for p in await ctx.directory.people(user_id)
    ]
    result = await run_for_user(
        user_id,
        now,
        people,
        quiet=quiet,
        free=free,
    )
    if result["nudge_id"]:
        card = CallCard(
            person_id=UUID(result["picked_person_id"]), nudge_id=UUID(result["nudge_id"])
        )
        await tell(ctx, user_id, card, UUID(result["nudge_id"]), "nudged")
    return result
