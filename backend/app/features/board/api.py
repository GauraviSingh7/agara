"""The addresses for the board."""

from uuid import UUID

from fastapi import APIRouter

from app.voice.context import Context, Owner

from . import service
from .models import BoardOut, ItemIn, ItemOut, WatchIn, WatchOut

router = APIRouter(prefix="/v1/board", tags=["board"])


@router.get("")
async def read(ctx: Context, owner: Owner) -> BoardOut:
    """Your own items, and those that the people you are linked with."""
    return await service.board(ctx, owner)


@router.post("", status_code=201)
async def add(ctx: Context, owner: Owner, body: ItemIn) -> ItemOut:
    return await service.add(ctx, owner, body)


@router.put("/{item_id}")
async def change(ctx: Context, owner: Owner, item_id: UUID, body: ItemIn) -> ItemOut:
    return await service.change(ctx, owner, item_id, body)


@router.delete("/{item_id}", status_code=204)
async def remove(ctx: Context, owner: Owner, item_id: UUID) -> None:
    await service.remove(ctx, owner, item_id)


@router.put("/{item_id}/me-too", status_code=204)
async def me_too(ctx: Context, owner: Owner, item_id: UUID) -> None:
    """Say that you want to do it too. Its owner sees that."""
    await service.me_too(ctx, owner, item_id, True)


@router.delete("/{item_id}/me-too", status_code=204)
async def not_me(ctx: Context, owner: Owner, item_id: UUID) -> None:
    await service.me_too(ctx, owner, item_id, False)


@router.post("/{item_id}/watch")
async def watch_together(ctx: Context, owner: Owner, item_id: UUID, body: WatchIn) -> WatchOut:
    """Your agent books a time to watch it together on Google Meet, and tells you both."""
    return await service.watch_together(ctx, owner, item_id, body.person_id)
