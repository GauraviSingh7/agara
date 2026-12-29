"""The addresses for the bell."""

from fastapi import APIRouter

from app.voice.context import Context, Owner

from . import service
from .service import AlertsOut

router = APIRouter(prefix="/v1/alerts", tags=["alerts"])


@router.get("")
async def read(ctx: Context, owner: Owner) -> AlertsOut:
    """The newest first, each as you know the person."""
    return await service.alerts(ctx, owner)


@router.post("/read", status_code=204)
async def read_all(ctx: Context, owner: Owner) -> None:
    """The bell was opened, so nothing in it is new any more."""
    await service.read_all(ctx, owner)
