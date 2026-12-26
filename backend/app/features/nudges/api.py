from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from app.core.auth import CurrentUser, require_current_user
from app.features.nudges import queries, service
from app.features.nudges.models import Nudge, NudgeView

router = APIRouter(prefix="/v1/nudges", tags=["nudges"])


@router.get("/{nudge_id}", response_model=NudgeView)
async def get_nudge(
    nudge_id: UUID, user: Annotated[CurrentUser, Depends(require_current_user)]
) -> NudgeView:
    n = await queries.store().get(nudge_id)
    if n is None or n.owner_id != user.id:
        raise HTTPException(status_code=404, detail="not found")
    return _view(await service.mark_opened(user.id, nudge_id) or n)


@router.get("", response_model=list[NudgeView])
async def list_nudges(
    user: Annotated[CurrentUser, Depends(require_current_user)],
) -> list[NudgeView]:
    return [_view(n) for n in await queries.store().for_owner(user.id)]


def _view(n: Nudge) -> NudgeView:
    return NudgeView(
        id=n.id, person_name=n.person_name, reason=n.reason, created_at=n.created_at, state=n.state
    )
