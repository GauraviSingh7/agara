"""Makes the copy of the app that is served at /demo."""

import tempfile
from collections.abc import Callable
from pathlib import Path
from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from app.core.auth import CurrentUser, get_current_user
from app.core.config import Settings
from app.voice.settings import VoiceSettings

from .visits import Visits

PATH = "/demo"
MEET = """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Your call · Agara demo</title>
<style>
  body { display: grid; place-content: center; min-height: 100vh; margin: 0; padding: 24px;
    box-sizing: border-box; background: #080808; color: #f4eedf; font: 18px/1.5 sans-serif; }
  main { max-width: 32rem; }
  h1 { font: 400 40px/1.1 Georgia, serif; }
  a { color: inherit; }
</style>
<main>
  <h1>Your call would open here</h1>
  <p>This is the demo, so there is no real meeting behind this link. With Google Calendar connected,
  Agara makes a Google Meet link for the call, and both of you get it.</p>
  <p><a href="/demo">Back to the demo</a></p>
</main>
</html>"""


class PersonOut(BaseModel):
    id: UUID
    name: str


class VisitOut(BaseModel):
    # Whoever knows an ID can be that person, so only this visitor is told them.
    people: list[PersonOut]


def make_demo(
    create_app: Callable[[Settings, VoiceSettings], FastAPI],
    settings: Settings,
    voice: VoiceSettings,
) -> FastAPI:
    """The same app without the database, Supabase or Google, and with a budget of its own."""
    address = settings.public_url.rstrip("/") + PATH
    apart = {"public_url": address, "supabase_url": "", "supabase_service_key": None}
    return create_app(
        settings.model_copy(
            update=apart
            | {
                "app_env": "demo",
                "supabase_publishable_key": "",
                "supabase_service_key": "",
                "database_url": "",
                "google_client_id": "",
                "google_client_secret": "",
            }
        ),
        voice.model_copy(
            update=apart
            | {
                # The voice half only runs without a database in development.
                "app_env": "development",
                "database_url": None,
                "demo_data": False,
                "demo_phone": None,
                "local_files_dir": Path(tempfile.gettempdir()) / "agara-demo",
                "sarvam_daily_rupees": voice.sarvam_demo_daily_rupees,
            }
        ),
    )


def install_visits(app: FastAPI, visits: Visits) -> None:
    app.dependency_overrides[get_current_user] = _visitor

    @app.post("/v1/visit", tags=["demo"])
    async def visit() -> VisitOut:
        """Nobody signs in here. Each visit makes new people."""
        people = await visits.start()
        return VisitOut(people=[PersonOut(id=user_id, name=name) for user_id, name in people])

    @app.get("/meet/{code}", response_class=HTMLResponse, include_in_schema=False)
    async def meet(code: str) -> str:
        """Where the links from `SampleCalendars` lead, in place of Google Meet."""
        return MEET


async def _visitor(
    request: Request, x_demo_user: Annotated[str, Header(alias="X-Demo-User")] = ""
) -> CurrentUser:
    """Only someone from a visit since the last restart. For others the page starts a new one."""
    try:
        user_id = UUID(x_demo_user)
    except ValueError:
        user_id = None
    account = user_id and await request.app.state.accounts.get(user_id)
    if not account:
        raise HTTPException(401, "This demo has ended. Please start again.")
    return CurrentUser(id=user_id, name=account.name)
