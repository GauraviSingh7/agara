"""Google Calendar sign-ins are kept sealed, so a copy of the table alone opens nobody's calendar.

The Postgres runs need a test database, as in tests/conftest.py, and are skipped without one.
"""

import asyncio
from uuid import UUID

import psycopg
from cryptography.fernet import Fernet
from pydantic import SecretStr

import app.main as main
from app.calendar.google_oauth import CALENDAR_SCOPES, SCOPES
from app.calendar.tokens import CalendarAccount, MemoryCalendarAccounts, PostgresCalendarAccounts
from app.core.config import get_settings
from app.db.pool import make_pool
from app.features.memories.sealed import Seal
from app.voice.settings import get_voice_settings

OM = UUID(int=1)
TOKEN = "1//refresh-token-from-google"
KEY = Fernet.generate_key().decode()


def _with_om(url: str) -> None:
    with psycopg.connect(url, autocommit=True) as db:
        db.execute("insert into auth.users values (%s)", (OM,))


def _round_trip(url: str, saved_with: Seal, read_with: Seal):
    async def work():
        async with make_pool(url) as pool:
            await PostgresCalendarAccounts(pool, saved_with).save(
                CalendarAccount(OM, "om@example.com", TOKEN)
            )
            return await PostgresCalendarAccounts(pool, read_with).get(OM)

    return asyncio.run(work())


def test_only_what_booking_and_busy_times_need_is_asked_for():
    assert CALENDAR_SCOPES == {
        "https://www.googleapis.com/auth/calendar.events",
        "https://www.googleapis.com/auth/calendar.freebusy",
    }
    assert "https://www.googleapis.com/auth/calendar.readonly" not in SCOPES


def test_the_table_never_holds_the_token_itself(database_url):
    _with_om(database_url)

    account = _round_trip(database_url, Seal(KEY), Seal(KEY))

    assert account.refresh_token == TOKEN
    with psycopg.connect(database_url) as db:
        [stored] = db.execute("select refresh_token from calendar_accounts").fetchone()
    assert TOKEN not in stored


def test_sealed_with_another_key_it_is_as_if_not_connected(database_url):
    _with_om(database_url)

    assert _round_trip(database_url, Seal(KEY), Seal(Fernet.generate_key().decode())) is None


def _google(app_env: str, key: str | None, database_url: str | None = None):
    settings = get_settings().model_copy(
        update={"app_env": app_env, "google_client_id": "id", "google_client_secret": "secret"}
    )
    voice = get_voice_settings().model_copy(
        update={
            "app_env": app_env,
            "encryption_key": SecretStr(key) if key else None,
            "database_url": SecretStr(database_url) if database_url else None,
        }
    )
    url = database_url
    pool = make_pool(url) if url else None
    return main.google_tokens(settings, voice, pool)


def test_without_a_key_a_real_server_keeps_no_calendar_sign_ins():
    google = _google("production", None, "postgresql://postgres:local@localhost:1/agara")

    assert google is None


def test_with_a_key_sign_ins_are_kept_sealed():
    google = _google("production", KEY, "postgresql://postgres:local@localhost:1/agara")

    assert isinstance(google._accounts, PostgresCalendarAccounts)


def test_without_a_database_they_are_kept_in_memory():
    google = _google("development", None)

    assert isinstance(google._accounts, MemoryCalendarAccounts)
