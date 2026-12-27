"""
Nudge selection and recording.

pick_one(): given the user's free windows + their people + "now", picks at most
one nudgeable person (SRS flow A, step 2). Pure function — fed by the scheduler.

After the 26 Dec plan shift, the created Nudge is also surfaced into the user's
chat as a CallCard via `tell(ctx, user_id, CallCard(...), nudge.id, "nudged")`.
That `tell` call lives in the scheduler's nudge job, not here, because this
module stays dependency-free for unit tests.
"""
from __future__ import annotations

from datetime import datetime, time
from uuid import UUID, uuid5

from app.calendar.slots import FreeSlot
from app.core.config import get_settings
from app.core.matching import contains_now
from app.core.rhythm import PersonRhythm, is_due, nudge_cooldown_ok, priority
from app.core.time_utils import is_quiet
from app.features.nudges import queries
from app.features.nudges.models import Nudge, NudgeState


def pick_one(
    people: list[PersonRhythm],
    free_slots: list[FreeSlot],
    now: datetime,
    quiet: tuple[time, time] | None = None,
) -> PersonRhythm | None:
    """One person who is due, outside quiet hours, with at most one unasked
    nudge a day, inside a free calendar slot. `quiet` is the user's own
    (from, until), read on `now`'s clock; without it, the app's default."""
    settings = get_settings()
    if quiet is None:
        quiet = (time(settings.quiet_hours_start), time(settings.quiet_hours_end))
    if is_quiet(now, *quiet):
        return None
    if contains_now(free_slots, now) is None:
        return None

    candidates = [
        p for p in people
        if is_due(p, now) and nudge_cooldown_ok(p, now, settings.daily_nudge_limit)
    ]
    if not candidates:
        return None
    candidates.sort(key=lambda p: (priority(p, now), p.name), reverse=True)
    return candidates[0]


def daily_id(owner_id: UUID, now: datetime, sent_today: int) -> UUID:
    """The same for every copy of the app: the owner's day (on `now`'s clock), and how many
    unasked nudges it already had. Two copies ticking together write one row, not two."""
    return uuid5(owner_id, f"nudge {now.date().isoformat()} {sent_today}")


async def create_nudge(
    owner_id: UUID,
    person: PersonRhythm,
    reason: str,
    now: datetime,
    asked: bool = False,
    nudge_id: UUID | None = None,
) -> Nudge:
    """Returns the nudge as saved: with a `nudge_id` another copy already used, that copy's."""
    nudge = Nudge(
        owner_id=owner_id,
        person_id=person.person_id,
        person_name=person.name,
        reason=reason,
        created_at=now,
        asked=asked,
        **({"id": nudge_id} if nudge_id else {}),
    )
    await queries.store().add(nudge)
    return await queries.store().get(nudge.id) or nudge


async def mark_opened(owner_id: UUID, nudge_id: UUID) -> Nudge | None:
    return await _set_own(owner_id, nudge_id, NudgeState.opened)


async def mark_acted(owner_id: UUID, nudge_id: UUID) -> Nudge | None:
    return await _set_own(owner_id, nudge_id, NudgeState.acted)


async def _set_own(owner_id: UUID, nudge_id: UUID, state: NudgeState) -> Nudge | None:
    n = await queries.store().get(nudge_id)
    if n is None or n.owner_id != owner_id:
        return None
    return await queries.store().set_state(nudge_id, state)
