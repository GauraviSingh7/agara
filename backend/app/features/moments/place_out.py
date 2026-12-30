"""Where to meet, as each of the two people is shown it."""

from pydantic import BaseModel

from app.features.places.links import maps_link
from app.voice.context import VoiceContext

from .models import Moment, Place, PlaceKind, Way

# "Blue Tokai or Third Wave" is two places, so a map search would find neither.
_TWO_PLACES = (" or ", " ya ", " या ", " अथवा ", " ਜਾਂ ", " किंवा ")
_OTHER_SIDE: dict[PlaceKind, PlaceKind] = {"my_home": "their_home", "their_home": "my_home"}


class PlaceOut(BaseModel):
    kind: PlaceKind
    # Only for named and near.
    words: str | None
    map_url: str | None


def place_out(way: Way, place: Place | None, is_asker: bool) -> PlaceOut | None:
    """From the viewer's side: my_home is the home of whoever is looking. None for a call."""
    if way != "in_person":
        return None
    place = place or Place("open")
    kind = place.kind if is_asker else _OTHER_SIDE.get(place.kind, place.kind)
    words = place.words if kind in ("named", "near") else None
    is_one = words and not any(joined in f" {words.casefold()} " for joined in _TWO_PLACES)
    # A typed place may be anywhere, so no city is added to it.
    return PlaceOut(kind=kind, words=words, map_url=maps_link(words) if is_one else None)


async def location_of(ctx: VoiceContext, moment: Moment) -> str | None:
    """The place for a calendar, which both of them read, so a home has its owner's name."""
    place = moment.place
    if place is None or place.kind == "open":
        return None
    if place.words:
        return place.words
    if place.kind == "my_home":
        name = (await ctx.directory.profile(moment.asker_id)).name
    elif moment.other_id:
        name = (await ctx.directory.profile(moment.other_id)).name
    else:
        person = await ctx.directory.person(moment.asker_id, moment.person_id)
        name = person.nickname if person else None
    return f"{name}'s home" if name else None
