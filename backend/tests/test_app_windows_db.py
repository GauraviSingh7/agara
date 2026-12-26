"""On Windows the app needs the selector event loop to reach Postgres, and says so if it hasn't."""

import asyncio
import sys

import pytest
from pydantic import SecretStr

import app.main as main
from app.core.config import get_settings
from app.voice.dev import DEMO_USER
from app.voice.settings import get_voice_settings

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="Windows' own event loops")


def app_with(url: str):
    voice = get_voice_settings().model_copy(update={"database_url": SecretStr(url)})
    return main.create_app(get_settings(), voice)


async def start_and(app, work=None):
    async with app.router.lifespan_context(app):
        if work:
            return await work(app)


@windows_only
def test_on_windows_default_loop_it_stops_at_once_and_names_the_fix():
    # Nothing listens on port 1; the message must come before any attempt to connect.
    app = app_with("postgresql://postgres:local@localhost:1/agara")

    with pytest.raises(RuntimeError, match="--loop asyncio:SelectorEventLoop"):
        asyncio.run(start_and(app), loop_factory=asyncio.ProactorEventLoop)


@windows_only
def test_on_the_selector_loop_it_reads_and_writes_postgres(database_url):
    app = app_with(database_url)

    async def read(app):
        return await app.state.accounts.get(DEMO_USER)

    # Starting adds the demo users to Postgres; reading one back goes through the pool.
    assert asyncio.run(start_and(app, read), loop_factory=asyncio.SelectorEventLoop) is None
