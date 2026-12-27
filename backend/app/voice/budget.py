"""Limits on what we spend on Sarvam in a day: for everyone together, and for each person.

Over the limit the AI stops and everything else goes on: the real voice still plays, and the
chat still lets people tap a name. The costs are Sarvam's list prices, counted before each call.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from datetime import date, datetime
from typing import Protocol
from uuid import UUID
from zoneinfo import ZoneInfo

from psycopg import Rollback
from psycopg_pool import AsyncConnectionPool

INDIA = ZoneInfo("Asia/Kolkata")

# In paise, from https://docs.sarvam.ai/api/pricing on 25 December 2026.
LISTEN = 25  # up to 30 seconds at Rs 0.49 a minute
UNDERSTAND = 3  # about 1,500 tokens in and 200 out
PER_100_LETTERS = 20  # translating, and reading aloud
# One search for places, an estimate: about 60 paise of tokens in our trial (40,000 in, 10,000 out)
# at list price, and the rest for three web searches, whose price Sarvam does not publish.
FIND_PLACES = 200


def letters(text: str) -> int:
    return max(1, round(len(text) * PER_100_LETTERS / 100))


# Whose day a call to Sarvam counts towards. Set around the work, as it passes through many hands.
_spender: ContextVar[UUID | None] = ContextVar("spender", default=None)


@contextmanager
def spending_for(user_id: UUID) -> Iterator[None]:
    """Calls to Sarvam in here are this person's. A guest's answer counts for who sent the link."""
    token = _spender.set(user_id)
    try:
        yield
    finally:
        _spender.reset(token)


@dataclass(frozen=True)
class Limits:
    """The most for everyone together and for one person, in paise a day."""

    everyone: int
    each: int


class SpendStore(Protocol):
    async def add(self, day: date, paise: int, limits: Limits, user_id: UUID | None = None) -> bool:
        """Count this cost. False if it would go over either limit, and then nothing is counted."""


class MemorySpend:
    def __init__(self):
        self.days: dict[tuple[date, UUID | None], int] = {}

    async def add(self, day, paise, limits, user_id=None):
        new = {(day, None): limits.everyone}
        if user_id:
            new[day, user_id] = limits.each
        totals = {key: self.days.get(key, 0) + paise for key in new}
        if any(totals[key] > limit for key, limit in new.items()):
            return False
        self.days |= totals
        return True


class PostgresSpend:
    def __init__(self, pool: AsyncConnectionPool):
        self._pool = pool

    async def add(self, day, paise, limits, user_id=None):
        if paise > limits.everyone or (user_id and paise > limits.each):
            return False
        # Each is one statement, so two calls at the same moment cannot both slip under a limit.
        # A refusal by the second also undoes the first.
        async with self._pool.connection() as db, db.transaction() as both:
            if user_id:
                own = await db.execute(
                    "insert into ai_spend_by_person as spend (day, user_id, paise)"
                    " values (%s, %s, %s) on conflict (day, user_id)"
                    " do update set paise = spend.paise + excluded.paise"
                    " where spend.paise + excluded.paise <= %s",
                    (day, user_id, paise, limits.each),
                )
                if own.rowcount == 0:
                    return False
            total = await db.execute(
                "insert into ai_spend as spend (day, paise) values (%s, %s)"
                " on conflict (day) do update set paise = spend.paise + excluded.paise"
                " where spend.paise + excluded.paise <= %s",
                (day, paise, limits.everyone),
            )
            if total.rowcount == 0:
                raise Rollback(both)
            return True
        return False


class DailyLimit:
    def __init__(self, store: SpendStore, rupees: int, rupees_each: int | None = None):
        self._store = store
        self._limits = Limits(rupees * 100, (rupees if rupees_each is None else rupees_each) * 100)

    async def allows(self, paise: int) -> bool:
        today = datetime.now(INDIA).date()
        return await self._store.add(today, paise, self._limits, _spender.get())
