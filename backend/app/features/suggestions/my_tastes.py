"""A person reading and saving their own tastes."""

from dataclasses import replace
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.features.places.models import Kind, Need
from app.features.places.typed import MOST_LETTERS, typed_place
from app.voice.errors import Refused

from .taste_store import NeedsUnreadable, TasteStore
from .tastes import MOST_FAVOURITES, Tastes

UNREADABLE = "I can't open your saved tastes. Please save them again."
NOT_A_PLACE = (
    f"Write your area and city with letters, numbers, spaces, commas, dots and hyphens, "
    f"up to {MOST_LETTERS} each."
)
BOTH_OR_NEITHER = "Give both your area and your city, or neither."


class AreaIn(BaseModel):
    """Where they start from. Both, or both empty to forget it."""

    model_config = ConfigDict(extra="forbid")

    home_area: str | None
    city: str | None


class TastesIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    favourites: list[Kind] = Field(max_length=MOST_FAVOURITES)
    crossed: Kind | None
    needs: list[Need]
    price_ceiling: int = Field(ge=0, le=3)
    home_area: str | None
    city: str | None


class TastesOut(BaseModel):
    set: bool
    favourites: list[Kind]
    crossed: Kind | None
    needs: list[Need]
    price_ceiling: int
    home_area: str | None
    city: str | None


async def read(store: TasteStore, user_id: UUID) -> TastesOut:
    try:
        return _out(await store.get(user_id))
    except NeedsUnreadable:
        raise Refused(UNREADABLE) from None


async def save_area(store: TasteStore, user_id: UUID, new: AreaIn) -> TastesOut:
    """Only the two of them, so that nothing else they said changes, and nothing counts as said."""
    home_area, city = _home(new.home_area, new.city)
    try:
        before = await store.get(user_id)
    except NeedsUnreadable:
        # Saving over tastes we can't read would lose their needs.
        raise Refused(UNREADABLE) from None
    after = replace(before, home_area=home_area, city=city)
    await store.save(user_id, after)
    return _out(after)


async def save(store: TasteStore, user_id: UUID, new: TastesIn) -> TastesOut:
    home_area, city = _home(new.home_area, new.city)
    if new.crossed in new.favourites or len(set(new.favourites)) != len(new.favourites):
        raise Refused("Pick two different favourites at most, and cross out another kind.")
    try:
        before = await store.get(user_id)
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
        home_area=home_area,
        city=city,
        said=True,
    )
    await store.save(user_id, after)
    return _out(after)


def _out(tastes: Tastes) -> TastesOut:
    return TastesOut(
        set=tastes.said,
        favourites=list(tastes.favourites),
        crossed=tastes.crossed,
        needs=sorted(tastes.needs),
        price_ceiling=tastes.price_ceiling,
        home_area=tastes.home_area,
        city=tastes.city,
    )


def _home(area: str | None, city: str | None) -> tuple[str | None, str | None]:
    """Both as they are kept, or both None. An empty box is the same as null."""
    given = [text if text and text.strip() else None for text in (area, city)]
    if given == [None, None]:
        return None, None
    if None in given:
        raise Refused(BOTH_OR_NEITHER)
    typed = [typed_place(text) for text in given]
    if None in typed:
        raise Refused(NOT_A_PLACE)
    return typed[0], typed[1]
