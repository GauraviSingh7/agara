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
from app.core.config import get_settings
from app.core.rhythm import PersonRhythm, Rhythm
from app.features.auth.models import Account
from app.features.calls import talks
from app.features.chat.inbox import tell
from app.features.chat.models import CallCard
from app.features.nudges import queries as nudge_queries
from app.features.nudges import service as nudges
from app.features.reminders import service as reminders
from app.scheduler.people_provider import get_people_provider
from app.voice.context import VoiceContext

log = logging.getLogger("agara.nudges")


def _reason_for(person: PersonRhythm, now: datetime) -> str:
    """One line the chat card will show. Never counts the days (per the plan)."""
    if person.last_talked is None:
        return "you haven't spoken yet"
    gap = now - person.last_talked
    if gap > timedelta(weeks=4):
        return "it's been a while"
    if gap > timedelta(days=10):
        return "about time to catch up"
    return "a good moment to call"


async def run_for_user(
    user_id: UUID,
    now: datetime,
    people: list[PersonRhythm] | None = None,
    quiet: tuple[time, time] | None = None,
) -> dict[str, Any]:
    """`now` is on the user's own clock: their free hours, quiet hours and day all read it."""
    settings = get_settings()
    cal = get_calendar_client()
    fb = cal.get_free_slots(
        user_id,
        now,
        now + timedelta(hours=settings.scheduler_tick_minutes * 4 / 60),
    )

    fired = await reminders.fire_due_reminders(user_id, fb.slots, now)

    if people is None:
        people = get_people_provider().for_user(user_id, now)
    enriched: list[PersonRhythm] = []
    for p in people:
        stored = await nudge_queries.store().last_for(user_id, p.person_id)
        last_nudged = stored if stored is not None else p.last_nudged
        enriched.append(p.model_copy(update={"last_nudged": last_nudged}))
    pick = None
    if await nudge_queries.store().unasked_on_day(user_id, now) < settings.daily_nudge_limit:
        pick = nudges.pick_one(enriched, fb.slots, now, quiet)

    nudge_id: UUID | None = None
    if pick is not None:
        nudge = await nudges.create_nudge(user_id, pick, reason=_reason_for(pick, now), now=now)
        nudge_id = nudge.id

    return {
        "user_id": str(user_id),
        "now": now.isoformat(),
        "reminders_fired": [str(x) for x in fired],
        "nudge_id": str(nudge_id) if nudge_id else None,
        "picked_person": pick.name if pick else None,
        "picked_person_id": str(pick.person_id) if pick else None,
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
    # TODO(vaishnavi): each person's rhythm comes from the people table once it has one.
    people = [
        PersonRhythm(
            person_id=p.id,
            name=p.nickname,
            rhythm=Rhythm.weekly,
            # From "Yes" to "Did you two talk?".
            last_talked=await talks.store().last_talked(user_id, p.id),
        )
        for p in await ctx.directory.people(user_id)
    ]
    result = await run_for_user(
        user_id,
        now.astimezone(_zone_of(account)),
        people,
        quiet=(account.quiet_from, account.quiet_until),
    )
    if result["nudge_id"]:
        card = CallCard(
            person_id=UUID(result["picked_person_id"]), nudge_id=UUID(result["nudge_id"])
        )
        await tell(ctx, user_id, card, UUID(result["nudge_id"]), "nudged")
    return result
