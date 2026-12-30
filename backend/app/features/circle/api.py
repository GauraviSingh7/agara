from dataclasses import asdict
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Request

from app.features.nearby.api import Context as NearbyContext
from app.voice.context import Context, Owner

from . import links as linking
from . import service
from .links_store import LinkStore
from .models import Added, PersonIn, PersonOut
from .queries import PeopleStore

router = APIRouter(prefix="/v1/people", tags=["people"])


def get_people(request: Request) -> PeopleStore:
    return request.app.state.people


def get_links(request: Request) -> LinkStore:
    return request.app.state.links


People = Annotated[PeopleStore, Depends(get_people)]
Links = Annotated[LinkStore, Depends(get_links)]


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
async def remove(
    ctx: Context,
    people: People,
    links: Links,
    nearby: NearbyContext,
    owner: Owner,
    added_id: UUID,
) -> None:
    """Also unlinks the two of you, if you were linked."""
    await service.check_no_call(ctx, people, owner, added_id)
    await linking.undo(ctx, people, links, nearby, owner, added_id)
    await service.remove(ctx, people, owner, added_id)


def _show(person: Added) -> PersonOut:
    return PersonOut.model_validate(asdict(person))
