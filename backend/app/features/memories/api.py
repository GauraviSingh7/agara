from uuid import UUID

from fastapi import APIRouter

from app.voice.context import Context, Owner

from . import service
from .models import MemoryOut, NoteIn

router = APIRouter(prefix="/v1/memories", tags=["memories"])


@router.get("")
async def read(ctx: Context, owner: Owner) -> list[MemoryOut]:
    """Everything you told your agent about your people. Never anyone else's."""
    return await service.everything(ctx, owner)


@router.post("", status_code=201)
async def write(ctx: Context, owner: Owner, note: NoteIn) -> MemoryOut:
    """A note you write yourself about someone in your circle. It is kept like the rest."""
    return await service.write_note(ctx, owner, note)


@router.delete("/{fact_id}", status_code=204)
async def forget(ctx: Context, owner: Owner, fact_id: UUID) -> None:
    """Gone for good. Forgetting it twice is fine."""
    await service.forget(ctx, owner, fact_id)
