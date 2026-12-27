from uuid import UUID

from fastapi import APIRouter, Response

from app.voice.context import Context, Owner

from . import free_now, service
from .models import FreeNowOut, HomeOut

router = APIRouter(prefix="/v1/home", tags=["home"])


@router.get("")
async def home(ctx: Context, owner: Owner) -> HomeOut:
    """Your people, your next call and your reminders, for the cards around the chat."""
    return await service.home(ctx, owner)


@router.get("/free-now")
async def offers(ctx: Context, owner: Owner, response: Response) -> list[FreeNowOut]:
    response.headers["Cache-Control"] = "private, no-store"
    return await free_now.mine(ctx, owner)


@router.put("/free-now/{person_id}", status_code=204)
async def share(ctx: Context, owner: Owner, person_id: UUID) -> None:
    await free_now.share(ctx, owner, person_id)


@router.delete("/free-now/{person_id}", status_code=204)
async def stop(ctx: Context, owner: Owner, person_id: UUID) -> None:
    await free_now.stop(ctx, owner, person_id)
