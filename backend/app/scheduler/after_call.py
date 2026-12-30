"""Once an agreed call is over, each person is asked "Did you two talk?" in their chat. After a
meeting in person it is "Did you two meet?", a little later."""
from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from uuid import UUID

from app.features.chat.inbox import tell
from app.features.chat.models import TalkedCard
from app.features.moments.models import Moment
from app.voice.context import VoiceContext

log = logging.getLogger("agara.after_call")

CHECK_SECONDS = 60
# Nobody wants to be asked while they are still saying goodbye.
AFTER_MEETING = timedelta(minutes=30)


async def ask_after_calls(ctx: VoiceContext, user_ids: list[UUID], now: datetime) -> None:
    for user_id in user_ids:
        try:
            for moment in await ctx.moments.agreed(user_id):
                if moment.chosen_start is None:
                    continue
                wait = AFTER_MEETING if moment.is_meeting else timedelta()
                if moment.chosen_start + timedelta(minutes=moment.minutes) + wait > now:
                    continue  # not over yet
                person_id = await _other_side(ctx, user_id, moment)
                if person_id is None:
                    continue
                # Keyed on the start too, so a call moved and held again is asked about again.
                event = f"talked?:{moment.chosen_start.isoformat()}"
                card = TalkedCard(person_id=person_id, way=moment.way)
                await tell(ctx, user_id, card, moment.id, event)
        except Exception as error:  # noqa: BLE001
            # Such as a database that is restarting. The next round tries again.
            log.error("asking after a call failed: %s", type(error).__name__)


async def _other_side(ctx: VoiceContext, user_id: UUID, moment: Moment) -> UUID | None:
    """The other person in the call, as this user's circle knows them."""
    if user_id == moment.asker_id:
        return moment.person_id
    for person in await ctx.directory.people(user_id):
        if person.user_id == moment.asker_id:
            return person.id
    return None


async def keep_asking_after_calls(
    ctx: VoiceContext, everyone: Callable[[], Awaitable[list[UUID]]]
) -> None:
    """Runs for as long as the app does. Asks for everyone each round, so people new since count."""
    while True:
        try:
            await ask_after_calls(ctx, await everyone(), datetime.now(UTC))
        except Exception as error:  # noqa: BLE001
            log.error("could not list accounts: %s", type(error).__name__)
        await asyncio.sleep(CHECK_SECONDS)
