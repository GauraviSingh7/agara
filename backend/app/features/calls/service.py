"""Ringing someone from the chat, asking afterwards whether you talked, and what to tell them when
they don't pick up."""
from __future__ import annotations

import logging
from datetime import UTC, datetime, time, timedelta
from urllib.parse import quote
from uuid import UUID

from app.agent.times import quiet_windows
from app.features.calls import queries
from app.features.calls.models import CallChannel, CallLog, StartCallResponse
from app.features.chat.inbox import tell
from app.features.chat.models import TalkedCard
from app.features.moments.models import Window, without
from app.features.moments.service import taken
from app.features.nudges import service as nudge_service
from app.voice.context import VoiceContext
from app.voice.errors import NotFound, Refused
from app.voice.phone import international

log = logging.getLogger("agara.calls")
# A shorter promise is no use to the person who reads the note.
WORTH_SAYING = timedelta(minutes=15)


def build_link(channel: CallChannel, phone: str, message: str | None = None) -> str:
    """tel:+91... or https://wa.me/91XXXXXXXXXX?text=..."""
    digits = "".join(ch for ch in phone if ch.isdigit() or ch == "+")
    if channel == CallChannel.phone:
        return f"tel:{digits}"
    only_digits = digits.lstrip("+")
    url = f"https://wa.me/{only_digits}"
    if message:
        url += f"?text={quote(message)}"
    return url


async def start_call(
    ctx: VoiceContext,
    owner_id: UUID,
    person_id: UUID,
    channel: CallChannel = CallChannel.phone,
    nudge_id: UUID | None = None,
) -> StartCallResponse:
    """The link that rings them. Asks "Did you two talk?" in the chat for when you come back."""
    person = await ctx.directory.person(owner_id, person_id)
    if person is None:
        raise NotFound("We can't find that person.")
    if channel == CallChannel.whatsapp:
        number = international(person.whatsapp_phone)
    else:
        number = international(person.phone) or international(person.whatsapp_phone)
    if number is None:
        raise Refused(f"There's no number for {person.nickname} yet.")

    log = CallLog(
        owner_id=owner_id,
        person_id=person.id,
        person_name=person.nickname,
        channel=channel,
        started_at=datetime.now(UTC),
    )
    queries.put(log)
    if nudge_id:
        await nudge_service.mark_acted(owner_id, nudge_id)
    await tell(ctx, owner_id, TalkedCard(person_id=person.id), log.id, "talked?")
    return StartCallResponse(call_id=log.id, link=build_link(channel, number))


async def free_until(
    ctx: VoiceContext, user_id: UUID, now: datetime | None = None
) -> datetime | None:
    """Until when the user is free from now, for "I'm free till 9". It is rounded down to a quarter
    hour, so it never promises more than is true. None whenever we can't be sure."""
    now = now or datetime.now(UTC)
    profile = await ctx.directory.profile(user_id)
    here = now.astimezone(profile.time_zone)
    quiet = profile.quiet_hours
    if quiet and quiet[0] != quiet[1]:
        # Quiet hours come round within a day, and may start after midnight.
        ahead = [Window(here, here + timedelta(days=1))]
        ahead = without(ahead, quiet_windows(ahead, quiet, profile.time_zone))
    else:
        midnight = datetime.combine(here.date() + timedelta(days=1), time(), profile.time_zone)
        ahead = [Window(here, midnight)]
    # Not `free_for`: it takes a calendar that can't be read as free, which suits offering times
    # that are checked again later, but not a promise sent to someone.
    try:
        # `free` calls everything free without a calendar. Only `events` tells the two apart.
        if await ctx.calendars.events(user_id, Window(here, here + WORTH_SAYING)) is None:
            return None
        free = await ctx.calendars.free(user_id, ahead)
    except Exception as error:  # noqa: BLE001
        log.error("calendar check failed: %s", type(error).__name__)
        return None
    free = without(free, await taken(ctx, user_id))
    end = next((w.end for w in free if w.start <= here < w.end), None)
    if end is None:
        return None
    end = end.astimezone(profile.time_zone)
    end = end.replace(minute=end.minute - end.minute % 15, second=0, microsecond=0)
    return end if end - here >= WORTH_SAYING else None
