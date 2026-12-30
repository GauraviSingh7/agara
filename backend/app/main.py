"""The whole app: login, the chat and voice notes, nudges, and the built web pages.

uv run uvicorn app.main:app --reload
"""

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager, nullcontext, suppress
from functools import partial
from ipaddress import ip_address
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException
from psycopg.conninfo import conninfo_to_dict
from psycopg_pool import AsyncConnectionPool

from app.calendar.api import router as calendar_router
from app.calendar.calendars import GoogleCalendars
from app.calendar.samples import SampleCalendars
from app.calendar.titles import title_of
from app.calendar.tokens import GoogleTokens, MemoryCalendarAccounts, PostgresCalendarAccounts
from app.core.config import Settings, get_settings
from app.core.errors import install_error_handlers
from app.db.migrate import is_up_to_date
from app.db.pool import make_pool
from app.demo.app import PATH as DEMO_PATH
from app.demo.app import install_visits, make_demo
from app.demo.stores import OwnStores, UseOwnStores
from app.demo.visits import Visits
from app.features.actions.api import router as actions_router
from app.features.auth.api import ready_user
from app.features.auth.api import router as account_router
from app.features.auth.queries import MemoryAccounts, PostgresAccounts
from app.features.auth.service import AccountDirectory, NoPeople
from app.features.board.api import router as board_router
from app.features.calls import talks
from app.features.calls.api import router as calls_router
from app.features.chat.demo import add_demo_chat
from app.features.chat.nearby_card import tell_match
from app.features.circle.api import router as people_router
from app.features.circle.links_api import router as links_router
from app.features.circle.links_store import MemoryLinks, PostgresLinks
from app.features.circle.queries import MemoryPeople, PostgresPeople
from app.features.circle.service import Circle
from app.features.contacts.api import router as contacts_router
from app.features.home.api import router as home_router
from app.features.memories.sealed import Seal
from app.features.moments.place_out import location_of
from app.features.nearby import api as nearby_api
from app.features.nearby import service as nearby_service
from app.features.nudges.api import router as nudges_router
from app.features.nudges.queries import MemoryNudges, PostgresNudges, use_store

# Importing it also registers its executor with actions.
from app.features.reminders import service as _reminders  # noqa: F401
from app.features.reminders.api import router as reminders_router
from app.features.reminders.mine import keep_reminding
from app.scheduler.after_call import keep_asking_after_calls
from app.scheduler.before_call import keep_reminding_before_calls
from app.scheduler.deleted_calls import keep_asking_about_deleted_calls
from app.scheduler.nearby_cleanup import keep_deleting_presses
from app.scheduler.tick import keep_nudging
from app.scheduler.weekly_calls import keep_asking_every_week
from app.voice.dev import DEMO_RIYA, DEMO_USER, DemoDirectory, add_demo_users
from app.voice.install import build_context, install_voice
from app.voice.settings import VoiceSettings, get_voice_settings

log = logging.getLogger("agara.app")


def create_app(settings: Settings, voice: VoiceSettings) -> FastAPI:
    is_demo = settings.is_visitor_demo
    if not (settings.has_demo_login or is_demo) and not (
        settings.supabase_url and settings.supabase_publishable_key
    ):
        raise RuntimeError(
            "Set SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY for login."
            " Or set APP_ENV=development and leave SUPABASE_URL empty, to use made-up people."
        )
    if not is_demo:
        _check_address(settings)
    demo = make_demo(create_app, settings, voice) if settings.public_demo and not is_demo else None
    url = voice.database_url.get_secret_value() if voice.database_url else None
    pool = make_pool(url) if url else None
    accounts = (
        PostgresAccounts(pool, adds_users=voice.is_development and _is_on_this_computer(url))
        if pool
        else MemoryAccounts()
    )
    own_stores = OwnStores() if is_demo else None
    if not own_stores:
        use_store(PostgresNudges(pool) if pool else MemoryNudges())
        talks.use_store(talks.PostgresTalks(pool) if pool else talks.MemoryTalks())
    people = PostgresPeople(pool) if pool else MemoryPeople()
    made_up = DemoDirectory(voice.demo_phone) if settings.has_demo_login else NoPeople()

    context = build_context(voice, AccountDirectory(accounts, Circle(people, made_up)), pool)
    google = google_tokens(settings, voice, pool)
    if google:
        context.calendars = GoogleCalendars(
            google.access_token, google.email, partial(location_of, context), google.drop_key
        )
        context.calendars.title_lookup = partial(title_of, context)

    if is_demo:
        context.calendars = SampleCalendars(partial(title_of, context), settings.public_url)

    nearby = nearby_service.build(context.directory, pool)
    nearby.on_match.append(partial(tell_match, context))

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        if url and _is_proactor(asyncio.get_running_loop()):
            # uvicorn picks it on Windows, and psycopg's async mode can't use it.
            raise RuntimeError(
                "On Windows, start with: uvicorn app.main:app --loop asyncio:SelectorEventLoop"
            )
        if url and not is_up_to_date(url):
            raise RuntimeError("The database is behind. Run: uv run python -m app.db.migrate")
        runs_demo = demo.router.lifespan_context(demo) if demo else nullcontext()
        async with pool or nullcontext(), runs_demo:
            if pool and settings.has_demo_login:
                await add_demo_users(pool)
            if settings.has_demo_login and voice.demo_data:
                await add_demo_chat(context, DEMO_USER, DEMO_RIYA)
            with own_stores.in_use() if own_stores else nullcontext():
                tasks = [
                    asyncio.create_task(keep_reminding(context)),
                    asyncio.create_task(keep_nudging(context, accounts, settings)),
                    asyncio.create_task(keep_reminding_before_calls(context, accounts.everyone)),
                    asyncio.create_task(keep_asking_after_calls(context, accounts.everyone)),
                    asyncio.create_task(keep_asking_about_deleted_calls(context)),
                    asyncio.create_task(keep_asking_every_week(context)),
                    asyncio.create_task(keep_deleting_presses(nearby)),
                ]
            try:
                yield
            finally:
                for task in tasks:
                    task.cancel()
                for task in tasks:
                    with suppress(asyncio.CancelledError):
                        await task

    # The list of addresses is for us, and not for whoever finds the public one.
    shown = (
        {}
        if voice.is_development and not is_demo
        else {"docs_url": None, "redoc_url": None, "openapi_url": None}
    )
    app = FastAPI(title="Agara", lifespan=lifespan, **shown)
    app.state.settings = settings
    app.state.accounts = accounts
    app.state.people = people
    app.state.links = PostgresLinks(pool) if pool else MemoryLinks(people)
    app.state.google = google
    install_error_handlers(app)
    install_voice(app, context, ready_user)
    nearby_api.install(app, nearby)
    app.include_router(account_router)
    app.include_router(home_router)
    app.include_router(people_router)
    app.include_router(links_router)
    app.include_router(board_router)
    app.include_router(calendar_router)
    app.include_router(contacts_router)
    app.include_router(actions_router)
    app.include_router(nudges_router)
    app.include_router(calls_router)
    app.include_router(reminders_router)

    if is_demo:
        app.add_middleware(UseOwnStores, stores=own_stores)
        install_visits(app, Visits(context, accounts, people, context.calendars))
    if demo:
        app.mount(DEMO_PATH, demo)

    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        return {"status": "ok"}

    @app.api_route("/v1/{path:path}", methods=["GET", "POST"], include_in_schema=False)
    def no_such_address(path: str) -> None:
        # Otherwise the web page below would answer, and look like a success.
        raise HTTPException(404, "Not found")

    built = voice.guest_page.parent
    if (built / "index.html").is_file():
        # Every other address opens the web app, which has its own pages.
        app.frontend("/", directory=built, fallback="index.html")
    return app


def _check_address(settings: Settings) -> None:
    """Stops two mistakes that nobody would notice until it is too late."""
    url = urlsplit(settings.public_url)
    if settings.has_demo_login and not _is_at_home(url.hostname or ""):
        raise RuntimeError(
            "This is the demo login, and PUBLIC_URL is a public address. Anyone could open the app"
            " as somebody else. Set APP_ENV=production and the SUPABASE settings."
        )
    if settings.app_env != "development" and url.scheme != "https":
        raise RuntimeError(
            "Set PUBLIC_URL to the https address of the app. Links to WhatsApp are made with it,"
            " and phones only allow the microphone on https."
        )


def _is_at_home(host: str) -> bool:
    """This computer, or one on the same Wi-Fi, to try it on a phone."""
    try:
        return ip_address(host).is_private
    except ValueError:
        return host == "localhost" or host.endswith((".localhost", ".local"))


def google_tokens(
    settings: Settings, voice: VoiceSettings, pool: AsyncConnectionPool | None
) -> GoogleTokens | None:
    """Calendar sign-ins, kept sealed with ENCRYPTION_KEY. None without Google settings, and on a
    real server without a key: a refresh token in the clear would open someone's calendar."""
    if not (settings.google_client_id and settings.google_client_secret):
        return None
    key = voice.encryption_key and voice.encryption_key.get_secret_value()
    if pool and not key and not voice.is_development:
        log.warning("ENCRYPTION_KEY is not set, so Google Calendar can't be connected")
        return None
    accounts = PostgresCalendarAccounts(pool, Seal(key)) if pool else MemoryCalendarAccounts()
    return GoogleTokens(settings.google_client_id, settings.google_client_secret, accounts)


def _is_proactor(loop: asyncio.AbstractEventLoop) -> bool:
    proactor = getattr(asyncio, "ProactorEventLoop", None)  # only on Windows
    return proactor is not None and isinstance(loop, proactor)


def _is_on_this_computer(url: str) -> bool:
    host = str(conninfo_to_dict(url).get("host") or "")
    return host in ("localhost", "127.0.0.1") or host.startswith("/")


def __getattr__(name: str) -> FastAPI:
    # Built when it is first asked for, so importing this module has no side effects.
    if name == "app":
        globals()["app"] = create_app(get_settings(), get_voice_settings())
        return globals()["app"]
    raise AttributeError(name)
