"""
Nudge store. In-memory for now; swap for Postgres (migration 0021_nudges.sql).
"""
from __future__ import annotations

from collections.abc import Iterable
from datetime import datetime
from uuid import UUID

from app.features.nudges.models import Nudge, NudgeState

_STORE: dict[UUID, Nudge] = {}


def put(nudge: Nudge) -> Nudge:
    _STORE[nudge.id] = nudge
    return nudge


def get(nudge_id: UUID) -> Nudge | None:
    return _STORE.get(nudge_id)


def set_state(nudge_id: UUID, state: NudgeState) -> Nudge | None:
    n = _STORE.get(nudge_id)
    if n is None:
        return None
    updated = n.model_copy(update={"state": state})
    _STORE[nudge_id] = updated
    return updated


def latest_for_owner(owner_id: UUID) -> Iterable[Nudge]:
    return (n for n in _STORE.values() if n.owner_id == owner_id)


def latest_nudged_date_for(owner_id: UUID, person_id: UUID):
    dates = [
        n.created_at for n in _STORE.values()
        if n.owner_id == owner_id and n.person_id == person_id
    ]
    return max(dates) if dates else None


def unasked_on_day(owner_id: UUID, now: datetime) -> int:
    """How many nudges the user didn't ask for went out on `now`'s day, in `now`'s zone."""
    return sum(
        1 for n in _STORE.values()
        if n.owner_id == owner_id
        and not n.asked
        and n.created_at.astimezone(now.tzinfo).date() == now.date()
    )


def clear() -> None:
    _STORE.clear()
