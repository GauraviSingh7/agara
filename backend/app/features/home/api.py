from fastapi import APIRouter

from app.voice.context import Context, Owner

from . import service
from .models import HomeOut

router = APIRouter(prefix="/v1/home", tags=["home"])


@router.get("")
async def home(ctx: Context, owner: Owner) -> HomeOut:
    """Your people, your next call and your reminders, for the cards around the chat."""
    return await service.home(ctx, owner)
