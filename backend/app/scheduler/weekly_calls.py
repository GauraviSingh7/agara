"""Asks for next week's call once this week's is over. See `features/moments/weekly.py`."""

import asyncio
import logging

from app.features.moments.weekly import ask_for_next_week
from app.voice.context import VoiceContext

log = logging.getLogger("agara.weekly")

CHECK_SECONDS = 300


async def keep_asking_every_week(ctx: VoiceContext) -> None:
    """Runs for as long as the app does."""
    while True:
        try:
            await ask_for_next_week(ctx)
        except Exception as error:  # noqa: BLE001
            log.error("asking every week failed: %s", type(error).__name__)
        await asyncio.sleep(CHECK_SECONDS)
