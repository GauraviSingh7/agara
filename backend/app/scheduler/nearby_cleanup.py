"""Deletes presses that have run out, with their area or cell. See docs/nearby.md."""

import asyncio
import logging

from app.features.nearby import service

log = logging.getLogger("agara.nearby")

CHECK_SECONDS = 300


async def keep_deleting_presses(nearby: service.Nearby) -> None:
    """Runs for as long as the app does."""
    while True:
        try:
            await service.delete_expired(nearby)
        except Exception as error:  # noqa: BLE001
            # Only the kind of error, which could otherwise hold a row. The next round tries again.
            log.error("deleting presses failed: %s", type(error).__name__)
        await asyncio.sleep(CHECK_SECONDS)
