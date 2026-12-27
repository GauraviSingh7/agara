"""The addresses for suggestions, for your own tastes, and for the areas you can choose."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field

from app.features.chat.models import SuggestionsOut
from app.features.chat.suggestion_card import suggestion_card
from app.features.nearby.consent import is_still_linked
from app.features.places.search import area_names
from app.voice.context import Context, Owner, VoiceContext
from app.voice.errors import NotFound, Refused

from . import my_tastes, service
from .context import Suggestions
from .learn import Answer
from .moment_meetings import MomentMeetings
from .my_tastes import TastesIn, TastesOut
from .offered import changed_since

router = APIRouter(prefix="/v1", tags=["suggestions"])

OFF = "Place suggestions and tastes are off on this server."


def _suggestions(ctx: Context) -> Suggestions:
    if ctx.suggestions is None:
        raise Refused(OFF)
    return ctx.suggestions


Kept = Annotated[Suggestions, Depends(_suggestions)]


class AreaOut(BaseModel):
    id: str
    name: str


class SendIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cross_out: str | None = Field(default=None, max_length=80)


class PickIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    place_id: str = Field(max_length=80)
    start: AwareDatetime


class RefuseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: Answer
    place_id: str | None = Field(default=None, max_length=80)


@router.get("/tastes")
async def tastes(kept: Kept, owner: Owner) -> TastesOut:
    """Your own, which nobody else ever sees."""
    return await my_tastes.read(kept.tastes, owner)


@router.put("/tastes")
async def save_tastes(kept: Kept, owner: Owner, body: TastesIn) -> TastesOut:
    return await my_tastes.save(kept, owner, body)


@router.get("/places/areas")
async def areas(ctx: Context, owner: Owner) -> list[AreaOut]:
    """The areas in our list. Their ids are what tastes and "Up for a plan?" are sent."""
    places = ctx.suggestions.places if ctx.suggestions else ()
    return [AreaOut(id=key, name=name) for key, name in sorted(area_names(places).items())]


@router.post("/suggestions/{set_id}/send")
async def send(
    ctx: Context, kept: Kept, owner: Owner, set_id: UUID, body: SendIn
) -> SuggestionsOut:
    """Your yes, with one place crossed out or none. Only now is anything sent."""
    one = await kept.sets.get(set_id)
    if (
        one
        and one.asker_id == owner
        and not await is_still_linked(ctx.directory, owner, one.person_id, one.other_id)
    ):
        raise Refused("You two are not linked any more.")
    await service.send(
        ctx.directory,
        kept.tastes,
        kept.sets,
        MomentMeetings(ctx),
        kept.places,
        owner,
        set_id,
        body.cross_out,
    )
    return await _card(ctx, owner, set_id)


@router.post("/suggestions/{set_id}/pick")
async def pick(
    ctx: Context, kept: Kept, owner: Owner, set_id: UUID, body: PickIn
) -> SuggestionsOut:
    """One place and one time, which answers the whole thing."""
    await _check_still_on(ctx, kept, owner, set_id)
    await service.pick(
        kept.tastes,
        kept.sets,
        MomentMeetings(ctx),
        kept.places,
        owner,
        set_id,
        body.place_id,
        body.start,
    )
    return await _card(ctx, owner, set_id)


@router.post("/suggestions/{set_id}/refuse")
async def refuse(
    ctx: Context, kept: Kept, owner: Owner, set_id: UUID, body: RefuseIn
) -> SuggestionsOut:
    if body.answer == "yes":
        raise Refused("Choose a place and a time to say yes.")
    await _check_still_on(ctx, kept, owner, set_id)
    await service.refuse(
        kept.tastes, kept.sets, MomentMeetings(ctx), owner, set_id, body.answer, body.place_id
    )
    return await _card(ctx, owner, set_id)


async def _check_still_on(ctx: VoiceContext, kept: Suggestions, owner: UUID, set_id: UUID) -> None:
    """A meeting that was moved or cancelled meanwhile takes no answer through its places."""
    one = await kept.sets.get(set_id)
    if one and await changed_since(ctx, one, owner):
        raise Refused(service.GONE)


async def _card(ctx: VoiceContext, owner: UUID, set_id: UUID) -> SuggestionsOut:
    """The answer to each of these: the card as it is now."""
    card = await suggestion_card(ctx, owner, set_id)
    if card is None:
        raise NotFound(service.NOT_FOUND)
    return card
