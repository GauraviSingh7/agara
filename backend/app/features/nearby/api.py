"""The addresses under /v1/nearby. `install` adds them, and nothing calls it yet."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, FastAPI, Request

from app.voice.context import Owner

from . import service
from .logs import PREFIX, install_log_filter
from .models import Answer, PressRequest, State, SwitchOnRequest

router = APIRouter(prefix=PREFIX, tags=["nearby"])


def get_nearby(request: Request) -> service.Nearby:
    return request.app.state.nearby


Context = Annotated[service.Nearby, Depends(get_nearby)]


def install(app: FastAPI, nearby: service.Nearby) -> None:
    """Needs `install_voice` first, for the sign-in and the error messages."""
    app.state.nearby = nearby
    install_log_filter()
    app.include_router(router)


@router.get("/{person_id}", response_model=State)
async def state(ctx: Context, owner: Owner, person_id: UUID) -> State:
    return await service.state(ctx, owner, person_id)


@router.put("/{person_id}", response_model=State)
async def switch_on(ctx: Context, owner: Owner, person_id: UUID, body: SwitchOnRequest) -> State:
    return await service.switch_on(ctx, owner, person_id)


@router.delete("/{person_id}", status_code=204)
async def switch_off(ctx: Context, owner: Owner, person_id: UUID) -> None:
    await service.switch_off(ctx, owner, person_id)


@router.post("/{person_id}/press", response_model=Answer)
async def press(ctx: Context, owner: Owner, person_id: UUID, body: PressRequest) -> Answer:
    return await service.press(ctx, owner, person_id, body)


@router.delete("/{person_id}/press", status_code=204)
async def stop(ctx: Context, owner: Owner, person_id: UUID) -> None:
    await service.stop(ctx, owner, person_id)
