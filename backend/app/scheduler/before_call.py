"""A little before an agreed call, it shows up again in the chat, with its Join button. A meeting
in person shows up earlier, in time to set out.

Not held back by quiet hours: the two people chose this time themselves.
"""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.features.chat.inbox import tell
from app.features.chat.models import MomentCard
from app.voice.context import VoiceContext

log = logging.getLogger("agara.before_call")

LEAD = timedelta(minutes=15)
LEAD_TO_MEET = timedelta(minutes=60)
CHECK_SECONDS = 60


async def remind_before_calls(ctx: VoiceContext, user_ids: list[UUID], now: datetime) -> None:
    for user_id in user_ids:
        try:
            for moment in await ctx.moments.agreed(user_id):
                lead = LEAD_TO_MEET if moment.is_meeting else LEAD
                if moment.chosen_start and now < moment.chosen_start <= now + lead:
                    # Keyed on the start too, so a call moved to a new time is reminded again.
                    event = f"soon:{moment.chosen_start.isoformat()}"
                    await tell(ctx, user_id, MomentCard(moment_id=moment.id), moment.id, event)
        except Exception as error:  # noqa: BLE001
            # Such as a database that is restarting. The next round tries again.
            log.error("reminding before a call failed: %s", type(error).__name__)


async def keep_reminding_before_calls(
    ctx: VoiceContext, everyone: Callable[[], Awaitable[list[UUID]]]
) -> None:
    """Runs for as long as the app does. Every minute, so the reminder is never late."""
    while True:
        try:
            await remind_before_calls(ctx, await everyone(), datetime.now(UTC))
        except Exception as error:  # noqa: BLE001
            log.error("could not list accounts: %s", type(error).__name__)
        await asyncio.sleep(CHECK_SECONDS)
