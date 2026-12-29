"""The addresses for linking two accounts. A token is only sent in a body, never in an address."""

from uuid import UUID

from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.features.nearby.api import Context as NearbyContext
from app.voice.context import Context, Owner

from . import links as service
from .api import Links, People
from .models import InvitedBy, InviteOut, LinkOut

router = APIRouter(prefix="/v1", tags=["linking"])


class TokenIn(BaseModel):
    token: str = Field(min_length=1, max_length=100)


class AnswerIn(TokenIn):
    # The sender, in your own circle. Without it, they are added under `nickname`.
    person_id: UUID | None = None
    nickname: str | None = None


class ConfirmIn(BaseModel):
    invite_id: UUID


@router.get("/links")
async def states(ctx: Context, people: People, links: Links, owner: Owner) -> list[LinkOut]:
    """How things stand with each of your people who is linked, or about to be."""
    return await service.states(ctx, people, links, owner)


@router.post("/links/look")
async def look(ctx: Context, links: Links, owner: Owner, body: TokenIn) -> InvitedBy:
    return await service.look(ctx, links, owner, body.token)


@router.post("/links/answer", status_code=204)
async def answer(
    ctx: Context,
    people: People,
    links: Links,
    nearby: NearbyContext,
    owner: Owner,
    body: AnswerIn,
) -> None:
    await service.answer(
        ctx, people, links, nearby, owner, body.token, body.person_id, body.nickname
    )


@router.post("/people/{added_id}/invite")
async def invite(
    ctx: Context, people: People, links: Links, owner: Owner, added_id: UUID
) -> InviteOut:
    return await service.invite(ctx, people, links, owner, added_id)


@router.post("/people/{added_id}/link", status_code=204)
async def confirm(
    ctx: Context,
    people: People,
    links: Links,
    nearby: NearbyContext,
    owner: Owner,
    added_id: UUID,
    body: ConfirmIn,
) -> None:
    """Yes, the one who answered is this person."""
    await service.confirm(ctx, people, links, nearby, owner, added_id, body.invite_id)


@router.delete("/people/{added_id}/link", status_code=204)
async def undo(
    ctx: Context,
    people: People,
    links: Links,
    nearby: NearbyContext,
    owner: Owner,
    added_id: UUID,
) -> None:
    """Unlink, take an invite back, or say that it was not them."""
    await service.undo(ctx, people, links, nearby, owner, added_id)
