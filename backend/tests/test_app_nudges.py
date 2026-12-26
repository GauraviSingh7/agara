"""The running app keeps nudging the demo users, and stops when the app stops."""

import asyncio

from fastapi.testclient import TestClient

import app.main as main
from app.core.config import get_settings
from app.voice.dev import DEMO_RIYA, DEMO_USER
from app.voice.settings import get_voice_settings


def test_the_app_nudges_the_demo_users_while_it_runs(monkeypatch):
    seen = {}

    async def fake_keep_nudging(ctx, settings, user_ids):
        seen["user_ids"] = user_ids
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            seen["stopped"] = True
            raise

    monkeypatch.setattr(main, "keep_nudging", fake_keep_nudging)
    settings = get_settings()
    assert settings.has_demo_login, "tests run with the demo login"

    with TestClient(main.create_app(settings, get_voice_settings())) as client:
        assert client.get("/healthz").status_code == 200

    assert seen["user_ids"] == [DEMO_USER, DEMO_RIYA]
    assert seen["stopped"] is True
