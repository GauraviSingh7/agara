"""Runs the nudge job every few minutes, inside the app's own event loop.

An asyncio task rather than a scheduler thread, because the pick goes into the chat
through `tell`, which is async. Same shape as `reminders.mine.keep_reminding`.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime
from uuid import UUID

from app.core.config import Settings
from app.scheduler.nudge_job import nudge_into_chat
from app.voice.context import VoiceContext

log = logging.getLogger("agara.nudges")


async def nudge_everyone(ctx: VoiceContext, user_ids: list[UUID], now: datetime) -> None:
    for user_id in user_ids:
        try:
            await nudge_into_chat(ctx, user_id, now)
        except Exception as error:  # noqa: BLE001
            # Such as a database that is restarting. The next round tries again.
            log.error("nudging failed: %s", type(error).__name__)


async def keep_nudging(ctx: VoiceContext, settings: Settings, user_ids: list[UUID]) -> None:
    """Runs for as long as the app does."""
    while True:
        await nudge_everyone(ctx, user_ids, datetime.now(settings.tz))
        await asyncio.sleep(settings.scheduler_tick_minutes * 60)
