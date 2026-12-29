"""The one line that adds the voice half to the shared app: `install_voice(app, ...)`."""

import logging
from collections.abc import Awaitable, Callable
from functools import partial
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import FastAPI
from fastapi.responses import FileResponse
from psycopg_pool import AsyncConnectionPool

from app.features.alerts import api as alerts_api
from app.features.alerts.store import MemoryAlerts, PostgresAlerts
from app.features.board.store import MemoryBoard, PostgresBoard
from app.features.chat import api as chat_api
from app.features.chat.heard import offer_heard_time
from app.features.chat.inbox import tell_reply
from app.features.chat.queries import MemoryChat, PostgresChat
from app.features.guest import api as guest_api
from app.features.guest.attempts import WrongGuesses
from app.features.guest.queries import MemoryGuestLinks, PostgresGuestLinks
from app.features.home.offers import MemoryOffers, PostgresOffers
from app.features.memories import api as memories_api
from app.features.memories.sealed import Seal
from app.features.memories.store import MemoriesInMemory, MemoryStore, PostgresMemories
from app.features.moments import agents
from app.features.moments import api as moments_api
from app.features.moments.allowed import MemoryAllowed, PostgresAllowed
from app.features.moments.queries import MemoryMoments, PostgresMoments
from app.features.moments.weekly_store import MemoryWeekly, PostgresWeekly
from app.features.places.agent import SarvamAgent
from app.features.places.finder import Finder
from app.features.reminders import mine_api as reminders_api
from app.features.reminders.store import MemoryReminders, PostgresReminders
from app.features.suggestions import api as suggestions_api
from app.features.suggestions.context import Suggestions
from app.features.suggestions.searches import MemorySearches, PostgresSearches
from app.features.suggestions.store import MemorySets, PostgresSets
from app.features.suggestions.taste_store import MemoryTastes, PostgresTastes
from app.features.thoughts import api as thoughts_api
from app.features.thoughts.queries import MemoryThoughts, PostgresThoughts

from .budget import DailyLimit, MemorySpend, PostgresSpend
from .context import Directory, VoiceContext, signed_in_user
from .errors import NotFound, install_errors
from .files import Files, LocalFiles, SupabaseFiles, mime_of
from .logs import install_log_filter
from .queue import one_for_each_api
from .sarvam import Sarvam
from .settings import VoiceSettings

log = logging.getLogger("agara.voice")


def build_context(
    settings: VoiceSettings, directory: Directory, pool: AsyncConnectionPool | None = None
) -> VoiceContext:
    """Real services where they are set up. Development may run without them."""
    if pool is None and not settings.is_development:
        raise RuntimeError("Voice needs a database pool outside development.")
    # One count of what is spent, whatever it is spent on.
    limit = DailyLimit(
        PostgresSpend(pool) if pool else MemorySpend(),
        settings.sarvam_daily_rupees,
        settings.sarvam_daily_rupees_each,
    )
    sarvam = _sarvam(settings, limit)
    return VoiceContext(
        settings=settings,
        speech=sarvam,
        reader=sarvam,
        files=_files(settings),
        thoughts=PostgresThoughts(pool) if pool else MemoryThoughts(),
        guest_links=PostgresGuestLinks(pool) if pool else MemoryGuestLinks(),
        wrong_guesses=WrongGuesses(),
        moments=PostgresMoments(pool) if pool else MemoryMoments(),
        allowed=PostgresAllowed(pool) if pool else MemoryAllowed(),
        chat=PostgresChat(pool) if pool else MemoryChat(),
        reminders=PostgresReminders(pool) if pool else MemoryReminders(),
        offers=PostgresOffers(pool) if pool else MemoryOffers(),
        board=PostgresBoard(pool) if pool else MemoryBoard(),
        alerts=PostgresAlerts(pool) if pool else MemoryAlerts(),
        directory=directory,
        weekly=PostgresWeekly(pool) if pool else MemoryWeekly(),
        memories=_memories(settings, pool),
        suggestions=_suggestions(settings, pool, limit),
    )


def install_voice(
    app: FastAPI, context: VoiceContext, current_user: Callable[..., Awaitable[UUID]]
) -> None:
    app.state.voice = context
    app.dependency_overrides[signed_in_user] = current_user
    install_errors(app)
    install_log_filter()
    context.on_reply.append(partial(tell_reply, context))
    context.on_reply.append(partial(offer_heard_time, context))
    context.on_ask.append(partial(agents.first_look, context))
    app.include_router(chat_api.router)
    app.include_router(alerts_api.router)
    app.include_router(memories_api.router)
    app.include_router(moments_api.router)
    app.include_router(reminders_api.router)
    app.include_router(suggestions_api.router)
    app.include_router(thoughts_api.router)
    app.include_router(guest_api.owner_router)
    app.include_router(guest_api.guest_router)
    app.include_router(guest_api.page_router)
    if isinstance(context.files, LocalFiles):
        _serve_local_files(app, context.files)


def _sarvam(settings: VoiceSettings, limit: DailyLimit) -> Sarvam | None:
    if not settings.sarvam_api_key:
        return None
    return Sarvam(
        settings.sarvam_api_key.get_secret_value(),
        settings.sarvam_base_url,
        settings.sarvam_voice,
        limit,
        queues=one_for_each_api(settings.sarvam_calls_a_minute),
        backup_model=settings.sarvam_backup_model,
    )


def _memories(settings: VoiceSettings, pool: AsyncConnectionPool | None) -> MemoryStore | None:
    key = settings.encryption_key and settings.encryption_key.get_secret_value()
    if pool is None:
        return MemoriesInMemory()
    if not key and not settings.is_development:
        log.warning("ENCRYPTION_KEY is not set, so the agent remembers nothing about people")
        return None
    return PostgresMemories(pool, Seal(key))


def _suggestions(
    settings: VoiceSettings,
    pool: AsyncConnectionPool | None,
    limit: DailyLimit | None = None,
) -> Suggestions | None:
    key = settings.encryption_key and settings.encryption_key.get_secret_value()
    if pool is None:
        finder = _finder(settings, limit)
        return Suggestions(MemoryTastes(), MemorySets(), MemorySearches(), finder)
    if not key and not settings.is_development:
        log.warning("ENCRYPTION_KEY is not set, so no places are suggested and no tastes kept")
        return None
    return Suggestions(
        PostgresTastes(pool, Seal(key)),
        PostgresSets(pool),
        PostgresSearches(pool),
        _finder(settings, limit),
    )


def _finder(settings: VoiceSettings, limit: DailyLimit | None) -> Finder | None:
    if not (settings.sarvam_api_key and settings.sarvam_places_agent):
        return None
    key = settings.sarvam_api_key.get_secret_value()
    return Finder(SarvamAgent(key, settings.sarvam_places_agent), limit)


def _files(settings: VoiceSettings) -> Files:
    if settings.supabase_url and settings.supabase_service_key:
        return SupabaseFiles(
            settings.supabase_url,
            settings.supabase_service_key.get_secret_value(),
            settings.storage_bucket,
        )
    if not settings.is_development:
        raise RuntimeError("Voice needs Supabase Storage outside development.")
    under = urlsplit(settings.public_url).path.rstrip("/")
    return LocalFiles(settings.local_files_dir, under)


def _serve_local_files(app: FastAPI, files: LocalFiles) -> None:
    @app.get("/v1/files/{path:path}", include_in_schema=False)
    async def local_file(path: str, until: int, sig: str) -> FileResponse:
        found = files.open(path, until, sig)
        if found is None:
            raise NotFound("This link has expired.")
        # FileResponse answers range requests, which iPhones need before they play audio.
        # The type is ours, as Python's guess for .m4a is one that iPhones may not play.
        return FileResponse(
            found, media_type=mime_of(path), headers={"Cache-Control": "private, max-age=600"}
        )
