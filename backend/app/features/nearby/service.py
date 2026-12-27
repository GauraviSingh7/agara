"""Switching nearby on and off, pressing, and telling a pair that they matched.

Nothing about an area, a cell or who pressed is ever logged.
"""

import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime
from functools import partial
from uuid import UUID

from psycopg_pool import AsyncConnectionPool

from app.features.moments.models import now
from app.voice.context import Directory
from app.voice.errors import KindError

from . import consent, presses
from .match import matches
from .models import MATCH, NO_PLAN, Answer, Pair, PressRequest, State
from .store import MemoryNearby, NearbyStore, PostgresNearby

log = logging.getLogger("agara.nearby")

# Tells both people of a pair. It is given nothing about where either of them is.
MatchHook = Callable[[Pair], Awaitable[None]]


@dataclass
class Nearby:
    store: NearbyStore
    directory: Directory
    # Called once for each match. The chat adds itself here.
    on_match: list[MatchHook] = field(default_factory=list)
    clock: Callable[[], datetime] = now


def build(directory: Directory, pool: AsyncConnectionPool | None = None) -> Nearby:
    return Nearby(PostgresNearby(pool) if pool else MemoryNearby(), directory)


async def switch_on(nearby: Nearby, owner_id: UUID, person_id: UUID) -> State:
    other = await consent.account_to_switch_on(nearby.directory, owner_id, person_id)
    await nearby.store.switch_on(owner_id, other)
    return await _state(nearby, owner_id, other)


async def switch_off(nearby: Nearby, owner_id: UUID, person_id: UUID) -> None:
    other = await consent.account_of(nearby.directory, owner_id, person_id)
    if other:
        await nearby.store.switch_off(owner_id, other)


async def stop(nearby: Nearby, owner_id: UUID, person_id: UUID) -> None:
    """The area or cell is gone at once. The press stays used."""
    other = await consent.account_of(nearby.directory, owner_id, person_id)
    if other:
        await nearby.store.stop(owner_id, other)


async def state(nearby: Nearby, owner_id: UUID, person_id: UUID) -> State:
    other = await consent.account_of(nearby.directory, owner_id, person_id)
    if other is None:
        return State(on=False, can_press=False)
    return await _state(nearby, owner_id, other)


async def press(nearby: Nearby, owner_id: UUID, person_id: UUID, request: PressRequest) -> Answer:
    """`NO_PLAN` for everything but a match, failures too."""
    moment = nearby.clock()
    # Outside the net below: what is wrong with someone's own request, they may be told.
    mine = presses.read(request, moment)
    try:
        other = await consent.account_of(nearby.directory, owner_id, person_id)
        if other is None:
            return NO_PLAN
        linked = await consent.has_linked_back(nearby.directory, owner_id, other)
        decide = partial(matches, mine, now=moment)
        matched = await nearby.store.press(
            owner_id,
            other,
            mine,
            presses.day_of(moment),
            lambda theirs: decide(theirs) and linked,
        )
    except KindError:
        raise
    except Exception as error:
        # Only the kind of error: its message or trace could hold a row, with a place in it.
        log.error("a press failed: %s", type(error).__name__)
        return NO_PLAN
    if not matched:
        return NO_PLAN
    await _tell(nearby, Pair.of(owner_id, other))
    return MATCH


async def delete_expired(nearby: Nearby) -> int:
    """For the scheduler. Returns how many presses it deleted."""
    moment = nearby.clock()
    return await nearby.store.delete_expired(moment, presses.day_of(moment))


async def _state(nearby: Nearby, owner_id: UUID, other_id: UUID) -> State:
    moment = nearby.clock()
    today = presses.day_of(moment)
    on, mine, used = await nearby.store.own(owner_id, other_id, today)
    again = presses.next_day(used, today)
    return State(
        on=on,
        pressed_until=mine.until if mine and mine.until > moment else None,
        can_press=on and again == today,
        press_again_on=None if again == today else again,
    )


async def _tell(nearby: Nearby, pair: Pair) -> None:
    for hook in nearby.on_match:
        try:
            await hook(pair)
        except Exception as error:
            log.error("telling a pair failed: %s", type(error).__name__)
