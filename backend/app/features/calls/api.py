from fastapi import APIRouter

from app.features.calls import service
from app.features.calls.models import StartCallRequest, StartCallResponse
from app.voice.context import Context, Owner

router = APIRouter(prefix="/v1/calls", tags=["calls"])


@router.post("", response_model=StartCallResponse)
async def start(body: StartCallRequest, ctx: Context, owner: Owner) -> StartCallResponse:
    """Ring someone in your circle. The chat then asks whether you two talked."""
    return await service.start_call(ctx, owner, body.person_id, body.channel, body.nudge_id)
