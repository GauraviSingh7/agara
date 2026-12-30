from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Form, UploadFile
from pydantic import AwareDatetime

from app.features.thoughts import service as thoughts
from app.features.thoughts.api import read_upload
from app.voice.context import Context, Owner

from . import service, suggest
from .models import DroppedIn, MessageOut, PersonIn, TalkedIn, YesIn
from .show import show, show_all

router = APIRouter(prefix="/v1/chat/messages", tags=["chat"])


@router.post("", status_code=201)
async def say(
    ctx: Context,
    owner: Owner,
    jobs: BackgroundTasks,
    client_id: Annotated[UUID, Form(description="Made on the phone, so a resend is safe")],
    words: Annotated[str | None, Form()] = None,
    duration_ms: Annotated[int | None, Form()] = None,
    file: UploadFile | None = None,
) -> list[MessageOut]:
    """Say something to your agent, typed or as a voice note. Returns it, then what the
    agent answers."""
    voice = await read_upload(file, "voice")
    new = service.NewMessage(client_id, words, voice, duration_ms)
    mine, answers, thought = await service.say(ctx, owner, new)
    if thought:
        jobs.add_task(thoughts.write_words, ctx, owner, thought.id)
    return await show_all(ctx, [mine, *answers])


@router.get("")
async def latest(
    ctx: Context, owner: Owner, since: AwareDatetime | None = None
) -> list[MessageOut]:
    """Oldest first. With `since`, only what came after it."""
    return await show_all(ctx, await ctx.chat.latest(owner, since))


@router.get("/{message_id}")
async def get_message(ctx: Context, owner: Owner, message_id: UUID) -> MessageOut:
    return await show(ctx, await service.get(ctx, owner, message_id))


@router.post("/{message_id}/person")
async def choose_person(ctx: Context, owner: Owner, message_id: UUID, body: PersonIn) -> MessageOut:
    """Answer "Who do you mean?" by tapping a name."""
    return await show(ctx, await service.choose_person(ctx, owner, message_id, body.person_id))


@router.post("/{message_id}/yes")
async def say_yes(
    ctx: Context, owner: Owner, jobs: BackgroundTasks, message_id: UUID, body: YesIn
) -> MessageOut:
    """Agree to the plan on this card. Nothing reaches the other person before this."""
    message, thought = await service.say_yes(
        ctx, owner, message_id, body.words, body.place, body.as_call
    )
    if thought:
        jobs.add_task(thoughts.write_words, ctx, owner, thought.id)
    return await show(ctx, message)


@router.post("/{message_id}/suggest")
async def find_places(
    ctx: Context, owner: Owner, jobs: BackgroundTasks, message_id: UUID
) -> MessageOut:
    """ "Find us a place". The answer says it is looking, and the same message later holds the
    places, or says that there are none. Only you see them, until you say yes."""
    message, started = await suggest.suggest(ctx, owner, message_id)
    if started:
        jobs.add_task(suggest.look, ctx, owner, message_id)
    return await show(ctx, message)


@router.post("/{message_id}/talked")
async def answer_talked(ctx: Context, owner: Owner, message_id: UUID, body: TalkedIn) -> MessageOut:
    """ "Did you two talk?" Yes, or no answer."""
    return await show(ctx, await service.answer_talked(ctx, owner, message_id, body.talked))


@router.post("/{message_id}/dropped")
async def settle_dropped(
    ctx: Context, owner: Owner, message_id: UUID, body: DroppedIn
) -> MessageOut:
    """You deleted this call in Google Calendar: cancel it, find another time, or keep it."""
    return await show(ctx, await service.settle_dropped(ctx, owner, message_id, body.choice))
