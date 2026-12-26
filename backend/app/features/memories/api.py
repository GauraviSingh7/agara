from uuid import UUID

from fastapi import APIRouter

from app.voice.context import Context, Owner

from . import service

router = APIRouter(prefix="/v1/memories", tags=["memories"])


@router.delete("/{fact_id}", status_code=204)
async def forget(ctx: Context, owner: Owner, fact_id: UUID) -> None:
    """Gone for good. Forgetting it twice is fine."""
    await service.forget(ctx, owner, fact_id)
