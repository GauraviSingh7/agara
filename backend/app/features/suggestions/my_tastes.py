"""A person reading and saving their own tastes."""

from dataclasses import replace
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.features.places.models import Kind, Need
from app.features.places.search import area_names
from app.voice.errors import Refused

from .context import Suggestions
from .taste_store import NeedsUnreadable, TasteStore
from .tastes import MOST_FAVOURITES, Tastes, plain_area

UNREADABLE = "I can't open your saved tastes. Please save them again."


class TastesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    favourites: list[Kind] = Field(max_length=MOST_FAVOURITES)
    crossed: Kind | None
    needs: list[Need]
    price_ceiling: int = Field(ge=0, le=3)
    areas: list[str] = Field(max_length=50)


class TastesOut(BaseModel):
    set: bool
    favourites: list[Kind]
    crossed: Kind | None
    needs: list[Need]
    price_ceiling: int
    areas: list[str]


async def read(store: TasteStore, user_id: UUID) -> TastesOut:
    try:
        return _out(await store.get(user_id))
    except NeedsUnreadable:
        raise Refused(UNREADABLE) from None


async def save(kept: Suggestions, user_id: UUID, new: TastesIn) -> TastesOut:
    areas = frozenset(map(plain_area, new.areas))
    if not areas <= set(area_names(kept.places)):
        raise Refused("I don't know that area.")
    if new.crossed in new.favourites or len(set(new.favourites)) != len(new.favourites):
        raise Refused("Pick two different favourites at most, and cross out another kind.")
    try:
        before = await kept.tastes.get(user_id)
    except NeedsUnreadable:
        # They are saying it all again, so nothing is lost by starting over.
        before = Tastes()
    favourites = tuple(new.favourites)
    # Answering the first question again forgets what was learned about kinds, so only if they did.
    if (set(favourites), new.crossed) != (set(before.favourites), before.crossed):
        before = before.chose(favourites, new.crossed)
    after = replace(
        before,
        needs=frozenset(new.needs),
        price_ceiling=new.price_ceiling,
        areas=areas,
        said=True,
    )
    await kept.tastes.save(user_id, after)
    return _out(after)


def _out(tastes: Tastes) -> TastesOut:
    return TastesOut(
        set=tastes.said,
        favourites=list(tastes.favourites),
        crossed=tastes.crossed,
        needs=sorted(tastes.needs),
        price_ceiling=tastes.price_ceiling,
        areas=sorted(tastes.areas),
    )
