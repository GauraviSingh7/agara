"""Who has connected a Google Calendar, and the short-lived tokens that open it.

Only the refresh token is kept, and Google accepts it only together with our client secret. So a
copy of the table alone opens nobody's calendar. Access tokens stay in memory.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from typing import Protocol
from uuid import UUID

import httpx
from psycopg.rows import class_row
from psycopg_pool import AsyncConnectionPool

from app.calendar import google_oauth
from app.features.memories.sealed import Seal
from app.features.moments.models import now

log = logging.getLogger("agara.calendar")


@dataclass(frozen=True)
class CalendarAccount:
    user_id: UUID
    email: str | None
    refresh_token: str


class CalendarAccounts(Protocol):
    async def get(self, user_id: UUID) -> CalendarAccount | None: ...

    async def save(self, account: CalendarAccount) -> None: ...

    async def remove(self, user_id: UUID) -> None: ...


class MemoryCalendarAccounts:
    """For tests, and for working without a database. Forgets everything on restart."""

    def __init__(self):
        self.rows: dict[UUID, CalendarAccount] = {}

    async def get(self, user_id):
        return self.rows.get(user_id)

    async def save(self, account):
        self.rows[account.user_id] = account

    async def remove(self, user_id):
        self.rows.pop(user_id, None)


class PostgresCalendarAccounts:
    """Nobody can read this table as themselves, so the server connects as itself. The refresh
    token is sealed with ENCRYPTION_KEY: one sealed with another key counts as not connected."""

    def __init__(self, pool: AsyncConnectionPool, seal: Seal):
        self._pool, self._seal = pool, seal

    async def get(self, user_id):
        async with self._pool.connection() as db:
            cursor = db.cursor(row_factory=class_row(CalendarAccount))
            await cursor.execute(
                "select user_id, email, refresh_token from calendar_accounts where user_id = %s",
                (user_id,),
            )
            found = await cursor.fetchone()
        token = found and self._seal.open(found.refresh_token)
        if found and token is None:
            log.error("a calendar sign-in was sealed with another ENCRYPTION_KEY")
        return replace(found, refresh_token=token) if token else None

    async def save(self, account):
        async with self._pool.connection() as db:
            await db.execute(
                "insert into calendar_accounts (user_id, provider, email, refresh_token)"
                " values (%s, 'google', %s, %s) on conflict (user_id) do update"
                " set email = excluded.email, refresh_token = excluded.refresh_token,"
                " updated_at = now()",
                (account.user_id, account.email, self._seal.close(account.refresh_token)),
            )

    async def remove(self, user_id):
        async with self._pool.connection() as db:
            await db.execute("delete from calendar_accounts where user_id = %s", (user_id,))


class GoogleTokens:
    """`access_token` and `email` are what `GoogleCalendars` asks for."""

    def __init__(self, client_id: str, client_secret: str, accounts: CalendarAccounts):
        self.client_id = client_id
        self.client_secret = client_secret
        self._accounts = accounts
        self._open: dict[UUID, tuple[str, datetime]] = {}

    async def connect(self, user_id: UUID, tokens: google_oauth.OAuthTokens) -> None:
        await self._accounts.save(CalendarAccount(user_id, tokens.email, tokens.refresh_token))
        self._remember(user_id, tokens)

    async def account(self, user_id: UUID) -> CalendarAccount | None:
        return await self._accounts.get(user_id)

    async def email(self, user_id: UUID) -> str | None:
        account = await self._accounts.get(user_id)
        return account.email if account else None

    async def access_token(self, user_id: UUID) -> str | None:
        """One that still works, or None for someone who has not connected a calendar."""
        account = await self._accounts.get(user_id)
        if account is None:
            return None
        token, until = self._open.get(user_id, ("", now()))
        if until > now():
            return token
        try:
            fresh = await google_oauth.refresh_access_token(
                self.client_id, self.client_secret, account.refresh_token
            )
        except httpx.HTTPStatusError as error:
            if not _was_taken_back(error.response):
                raise
            # They removed Agara in their Google account, so here it is not connected either.
            await self._forget(user_id)
            return None
        self._remember(user_id, fresh)
        return fresh.access_token

    def drop_key(self, user_id: UUID) -> None:
        """Google refused the key it gave: ask for a fresh one next time, which says if the link
        was cancelled."""
        self._open.pop(user_id, None)

    async def disconnect(self, user_id: UUID) -> None:
        account = await self._accounts.get(user_id)
        await self._forget(user_id)
        if account:
            await google_oauth.revoke(account.refresh_token)

    async def _forget(self, user_id: UUID) -> None:
        self._open.pop(user_id, None)
        await self._accounts.remove(user_id)

    def _remember(self, user_id: UUID, tokens: google_oauth.OAuthTokens) -> None:
        # A minute early, so that it does not run out on the way.
        until = now() + timedelta(seconds=tokens.expires_in - 60)
        self._open[user_id] = (tokens.access_token, until)


def _was_taken_back(response: httpx.Response) -> bool:
    try:
        return response.json().get("error") == "invalid_grant"
    except (ValueError, AttributeError):
        return False
