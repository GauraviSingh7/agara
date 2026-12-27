from dataclasses import asdict
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from app.voice.context import Context, Owner

from . import service
from .models import Added, PersonIn, PersonOut
from .queries import PeopleStore

router = APIRouter(prefix="/v1/people", tags=["people"])


def get_people(request: Request) -> PeopleStore:
    return request.app.state.people


People = Annotated[PeopleStore, Depends(get_people)]


@router.get("")
async def list_people(people: People, owner: Owner) -> list[PersonOut]:
    """The people you added yourself, and can change."""
    return [_show(person) for person in await people.all(owner)]


@router.post("", status_code=201)
async def add(ctx: Context, people: People, owner: Owner, new: PersonIn) -> PersonOut:
    return _show(await service.add(ctx, people, owner, new))


@router.put("/{added_id}")
async def change(
    ctx: Context, people: People, owner: Owner, added_id: UUID, new: PersonIn
) -> PersonOut:
    return _show(await service.change(ctx, people, owner, added_id, new))


@router.delete("/{added_id}", status_code=204)
async def remove(ctx: Context, people: People, owner: Owner, added_id: UUID) -> None:
    await service.remove(ctx, people, owner, added_id)


def _show(person: Added) -> PersonOut:
    return PersonOut.model_validate(asdict(person))
