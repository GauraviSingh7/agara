"""While the app runs it nudges the demo users and reminds them before agreed calls."""

import asyncio

from fastapi.testclient import TestClient
from pydantic import SecretStr

import app.main as main
from app.core.config import get_settings
from app.features.calls import talks
from app.features.nudges.queries import MemoryNudges, PostgresNudges, use_store
from app.features.nudges.queries import store as nudge_store
from app.voice.dev import DEMO_RIYA, DEMO_USER
from app.voice.settings import get_voice_settings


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


def test_the_app_runs_its_loops_for_the_demo_users(monkeypatch):
    seen = {}
    monkeypatch.setattr(main, "keep_nudging", recorder(seen, "nudging"))
    monkeypatch.setattr(main, "keep_reminding_before_calls", recorder(seen, "before calls"))
    monkeypatch.setattr(main, "keep_asking_after_calls", recorder(seen, "after calls"))
    settings = get_settings()
    assert settings.has_demo_login, "tests run with the demo login"

    app = main.create_app(settings, get_voice_settings())
    with TestClient(app) as client:
        assert client.get("/healthz").status_code == 200

    _ctx, accounts, _settings, nudged = seen["nudging"]
    assert nudged == [DEMO_USER, DEMO_RIYA]
    # The same store the setup screen saves to, so their quiet hours and zone are read.
    assert accounts is app.state.accounts
    _ctx, reminded = seen["before calls"]
    assert reminded == [DEMO_USER, DEMO_RIYA]
    _ctx, asked = seen["after calls"]
    assert asked == [DEMO_USER, DEMO_RIYA]
    assert seen["nudging stopped"] and seen["before calls stopped"] and seen["after calls stopped"]
