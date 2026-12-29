"""What a booked call is called in the calendar, so it says who it is with."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.features.moments.models import Moment
    from app.voice.context import VoiceContext

FALLBACK = {False: "Agara call", True: "Agara meeting"}


async def title_of(ctx: VoiceContext, moment: Moment) -> str:
    """With someone who has no app, only the asker's calendar has it, so it uses the name they
    saved, such as "Call with Dadi". With two people who have the app, one event is shared by both
    calendars, so it names both: "Call: Om & Riya", or "Watch Piku: Om & Riya"."""
    meets = moment.is_meeting
    if moment.other_id is None:
        person = await ctx.directory.person(moment.asker_id, moment.person_id)
        if person is None:
            return FALLBACK[meets]
        return f"Meet {person.nickname}" if meets else f"Call with {person.nickname}"
    asker = (await ctx.directory.profile(moment.asker_id)).name
    other = (await ctx.directory.profile(moment.other_id)).name
    if moment.watching:
        return f"Watch {moment.watching}: {asker} & {other}"
    return f"{'Meet' if meets else 'Call'}: {asker} & {other}"
