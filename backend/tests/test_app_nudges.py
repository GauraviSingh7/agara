"""While the app runs it nudges the demo users and reminds them before agreed calls."""

import asyncio

from fastapi.testclient import TestClient

import app.main as main
from app.core.config import get_settings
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


def test_the_app_runs_its_loops_for_the_demo_users(monkeypatch):
    seen = {}
    monkeypatch.setattr(main, "keep_nudging", recorder(seen, "nudging"))
    monkeypatch.setattr(main, "keep_reminding_before_calls", recorder(seen, "before calls"))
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
    assert seen["nudging stopped"] and seen["before calls stopped"]
