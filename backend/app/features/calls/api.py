from fastapi import APIRouter

from app.features.calls import service
from app.features.calls.models import FreeUntil, StartCallRequest, StartCallResponse
from app.voice.context import Context, Owner

router = APIRouter(prefix="/v1/calls", tags=["calls"])


@router.post("", response_model=StartCallResponse)
async def start(body: StartCallRequest, ctx: Context, owner: Owner) -> StartCallResponse:
    """Ring someone in your circle. The chat then asks whether you two talked."""
    return await service.start_call(ctx, owner, body.person_id, body.channel, body.nudge_id)


@router.get("/free-until", response_model=FreeUntil)
async def free_until(ctx: Context, owner: Owner) -> FreeUntil:
    """Until when you are free, for the note after a call nobody answered. Only ever your own."""
    return FreeUntil(free_until=await service.free_until(ctx, owner))
