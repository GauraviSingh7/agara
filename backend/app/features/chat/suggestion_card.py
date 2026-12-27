"""The card with places, as each of the two people is shown it, as things stand now."""

from uuid import UUID

from app.features.places.links import maps_link
from app.features.suggestions import service as suggestions
from app.features.suggestions.offered import moved_on
from app.voice.context import VoiceContext
from app.voice.errors import NotFound

from .models import SuggestedPlaceOut, SuggestionsOut, TimeOut
from .recall import nickname_of


async def suggestion_card(ctx: VoiceContext, me: UUID, set_id: UUID) -> SuggestionsOut | None:
    """None when it is not theirs to see, or the other person has left their circle."""
    if ctx.suggestions is None:
        return None
    one = await ctx.suggestions.sets.get(set_id)
    try:
        view = await suggestions.see(ctx.suggestions.sets, me, set_id)
    except NotFound:
        return None
    nickname = await nickname_of(ctx, me, one.asker_id, one.person_id)
    if nickname is None:
        return None
    state = view.state
    if one.moment_id and state == "sent":
        if moved_on(one, await ctx.moments.get(one.moment_id)):
            state = "expired"
    areas = {place.id: place.area for place in ctx.suggestions.places}
    names = {card.place_id: card.name for card in view.cards}
    try:
        said = (await ctx.suggestions.tastes.get(me)).said
    except Exception:  # noqa: BLE001
        # Needs we can't open were still said, and a card must still show.
        said = True
    return SuggestionsOut(
        set_id=view.id,
        nickname=nickname,
        mine=view.mine,
        state=state,
        cards=[
            SuggestedPlaceOut(
                place_id=card.place_id,
                name=card.name,
                kind=card.kind,
                reasons=list(card.reasons),
                map_url=maps_link(card.name, areas.get(card.place_id)),
            )
            for card in view.cards
        ],
        times=[TimeOut(start=t.start, place_ids=list(t.place_ids)) for t in view.times],
        agreed=view.agreed,
        place_name=names.get(view.place_id),
        chosen_start=view.chosen_start,
        asks_tastes=not said,
    )
