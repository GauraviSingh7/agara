"""When someone deletes an agreed call in Google Calendar, their agent asks what they would like.

Nothing is cancelled for them, as it may have been a slip. The other person hears of it only once
they have chosen.
"""

import asyncio
import logging

from app.features.chat.inbox import tell
from app.features.chat.models import DroppedCard
from app.voice.context import VoiceContext

log = logging.getLogger("agara.deleted_calls")

CHECK_SECONDS = 120


async def ask_about_deleted_calls(ctx: VoiceContext) -> None:
    for moment in await ctx.moments.upcoming():
        try:
            dropped = await ctx.calendars.dropped(moment)
        except Exception as error:  # noqa: BLE001
            # Such as Google being slow. The next round looks again.
            log.error("looking for a deleted call failed: %s", type(error).__name__)
            continue
        latest = await ctx.moments.get(moment.id) if dropped else None
        if latest is None or (latest.state, latest.round) != (moment.state, moment.round):
            # Cancelled or moved in the chat while we looked, which removes the event as well.
            continue
        card = DroppedCard(moment_id=moment.id, round=moment.round)
        for user_id, mark in dropped.items():
            # The mark changes if they keep the call and delete it again.
            await tell(ctx, user_id, card, moment.id, f"dropped {moment.round} {mark}")


async def keep_asking_about_deleted_calls(ctx: VoiceContext) -> None:
    """Runs for as long as the app does."""
    while True:
        try:
            await ask_about_deleted_calls(ctx)
        except Exception as error:  # noqa: BLE001
            log.error("asking about deleted calls failed: %s", type(error).__name__)
        await asyncio.sleep(CHECK_SECONDS)
