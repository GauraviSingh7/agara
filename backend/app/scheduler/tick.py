"""Runs the nudge job every few minutes, inside the app's own event loop.

An asyncio task rather than a scheduler thread, because the pick goes into the chat
through `tell`, which is async. Same shape as `reminders.mine.keep_reminding`.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from uuid import UUID

from app.core.config import Settings
from app.features.auth.queries import AccountStore
from app.scheduler.nudge_job import nudge_into_chat
from app.voice.context import VoiceContext

log = logging.getLogger("agara.nudges")


async def nudge_everyone(
    ctx: VoiceContext, accounts: AccountStore, user_ids: list[UUID], now: datetime
) -> None:
    for user_id in user_ids:
        try:
            account = await accounts.get(user_id)
            if account is None:
                # Not set up yet: no quiet hours or zone of their own, and the chat refuses them.
                continue
            await nudge_into_chat(ctx, account, now)
        except Exception as error:  # noqa: BLE001
            # Such as a database that is restarting. The next round tries again.
            log.error("nudging failed: %s", type(error).__name__)


async def keep_nudging(
    ctx: VoiceContext, accounts: AccountStore, settings: Settings
) -> None:
    """Runs for as long as the app does. Someone who signs up today is in the next round."""
    while True:
        try:
            user_ids = await accounts.everyone()
        except Exception as error:  # noqa: BLE001
            log.error("could not list accounts: %s", type(error).__name__)
            user_ids = []
        await nudge_everyone(ctx, accounts, user_ids, datetime.now(UTC))
        await asyncio.sleep(settings.scheduler_tick_minutes * 60)
