"""While the app runs it nudges everyone and reminds them before agreed calls."""

import asyncio
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import SecretStr

import app.main as main
from app.core.config import get_settings
from app.features.calls import talks
from app.features.nudges.queries import MemoryNudges, PostgresNudges, use_store
from app.features.nudges.queries import store as nudge_store
from app.voice.settings import get_voice_settings

from .test_account import SETUP


def recorder(seen: dict, name: str):
    """Stands in for a loop that runs for as long as the app does."""

    async def loop(*args):
        seen[name] = args
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            seen[f"{name} stopped"] = True
            raise

    return loop


def test_nudges_are_kept_in_postgres_when_there_is_a_database():
    voice = get_voice_settings().model_copy(
        update={"database_url": SecretStr("postgresql://postgres:local@localhost:1/agara")}
    )

    main.create_app(get_settings(), voice)  # the pool only connects once the app starts

    assert isinstance(nudge_store(), PostgresNudges)
    assert isinstance(talks.store(), talks.PostgresTalks)


def test_nudges_are_kept_in_memory_without_one():
    use_store(PostgresNudges(None))
    talks.use_store(talks.PostgresTalks(None))
    voice = get_voice_settings().model_copy(update={"database_url": None})

    main.create_app(get_settings(), voice)

    assert isinstance(nudge_store(), MemoryNudges)
    assert isinstance(talks.store(), talks.MemoryTalks)


async def test_the_app_runs_its_loops_for_everyone_who_is_set_up(monkeypatch):
    seen = {}
    monkeypatch.setattr(main, "keep_nudging", recorder(seen, "nudging"))
    monkeypatch.setattr(main, "keep_reminding_before_calls", recorder(seen, "before calls"))
    monkeypatch.setattr(main, "keep_asking_after_calls", recorder(seen, "after calls"))
    app = main.create_app(
        get_settings(), get_voice_settings().model_copy(update={"database_url": None})
    )
    with TestClient(app) as client:
        user_id = uuid4()
        client.put("/v1/me", json=SETUP, headers={"X-Demo-User": str(user_id)})

    _ctx, accounts, _settings = seen["nudging"]
    # The same store the setup screen saves to, so their quiet hours and zone are read.
    assert accounts is app.state.accounts
    _ctx, everyone = seen["before calls"]
    # Asked again each round, so somebody who signed up a minute ago is in it.
    assert await everyone() == await accounts.everyone() == [user_id]
    _ctx, everyone_after = seen["after calls"]
    assert await everyone_after() == [user_id]
    assert seen["nudging stopped"] and seen["before calls stopped"] and seen["after calls stopped"]
