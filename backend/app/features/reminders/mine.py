"""Reminders set by talking to your agent. When one is due, it turns up in the chat.

They go to nobody else, so they are kept without asking first, and can be removed with one tap.
"""

import asyncio
import logging
from dataclasses import replace
from uuid import UUID, uuid5

from app.agent.repeats import Repeats, next_time
from app.features.chat.inbox import tell
from app.features.chat.models import CallCard, Card, ReminderCard
from app.features.moments.models import now
from app.voice.context import VoiceContext
from app.voice.errors import NotFound

from .store import OPEN, Reminder

log = logging.getLogger("agara.reminders")

CHECK_SECONDS = 15


async def finish(ctx: VoiceContext, owner_id: UUID, reminder_id: UUID) -> None:
    """Done, also before it rings. One that repeats still comes back the next time."""
    reminder = await ctx.reminders.get(owner_id, reminder_id)
    if reminder and reminder.repeats and reminder.state == "pending":
        await _plan_next(ctx, reminder)
    await _settle(ctx, owner_id, reminder_id, "done")


async def remove(ctx: VoiceContext, owner_id: UUID, reminder_id: UUID) -> None:
    """Gone, and it doesn't come back."""
    reminder = await ctx.reminders.get(owner_id, reminder_id)
    if reminder and reminder.repeats:
        await stop(ctx, owner_id, reminder.what, reminder.repeats)
        if reminder.state in OPEN:
            return
    await _settle(ctx, owner_id, reminder_id, "cancelled")


async def stop(ctx: VoiceContext, owner_id: UUID, what: str, repeats: Repeats) -> None:
    """Every one of a reminder that repeats: the one to come, and those not ticked off."""
    for reminder in await ctx.reminders.open(owner_id):
        if (reminder.what, reminder.repeats) == (what, repeats):
            await ctx.reminders.set_state(owner_id, reminder.id, "cancelled")


async def _plan_next(ctx: VoiceContext, reminder: Reminder) -> None:
    zone = (await ctx.directory.profile(reminder.owner_id)).time_zone
    # After now, so that a server that was off for a week does not catch up on every day.
    at = next_time(reminder.at, reminder.repeats, zone, after=max(now(), reminder.at))
    # The ID comes from this one, so that it is only made once.
    coming = replace(reminder, id=uuid5(reminder.id, "next"), at=at, state="pending")
    await ctx.reminders.save(coming)


async def _settle(ctx: VoiceContext, owner_id: UUID, reminder_id: UUID, state: str) -> None:
    if await ctx.reminders.set_state(owner_id, reminder_id, state):
        return
    # A second tap changes nothing.
    if await ctx.reminders.get(owner_id, reminder_id) is None:
        raise NotFound("We can't find that reminder.")


async def remind_due(ctx: VoiceContext) -> list[Reminder]:
    """Tell first and mark second. Cut off in between, it is told again, which adds nothing."""
    due = await ctx.reminders.due()
    for reminder in due:
        card: Card = ReminderCard(reminder_id=reminder.id, is_due=True)
        if reminder.person_id:
            # Someone to ring: their card has the Call button.
            card = CallCard(person_id=reminder.person_id, best_time=reminder.at)
        await tell(ctx, reminder.owner_id, card, reminder.id, "due")
        if reminder.repeats:
            await _plan_next(ctx, reminder)
            await _tick_off_earlier(ctx, reminder)
        await ctx.reminders.mark_fired(reminder.id)
    return due


async def _tick_off_earlier(ctx: VoiceContext, reminder: Reminder) -> None:
    """Yesterday's medicine is no longer to do, whether or not they ticked it off."""
    for earlier in await ctx.reminders.open(reminder.owner_id):
        is_same = (earlier.what, earlier.repeats) == (reminder.what, reminder.repeats)
        if is_same and earlier.state == "fired":
            await ctx.reminders.set_state(reminder.owner_id, earlier.id, "done")


async def keep_reminding(ctx: VoiceContext) -> None:
    """Runs for as long as the app does."""
    while True:
        try:
            await remind_due(ctx)
        except Exception as error:  # noqa: BLE001
            # Such as a database that is restarting. The next round tries again.
            log.error("reminding failed: %s", type(error).__name__)
        await asyncio.sleep(CHECK_SECONDS)
