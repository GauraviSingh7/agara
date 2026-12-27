"""Tells both of a pair that they are both up for a plan. Added to `nearby.on_match`."""

from uuid import UUID, uuid5

from app.features.moments.models import now
from app.features.nearby.models import Pair
from app.features.nearby.presses import day_of
from app.voice.context import VoiceContext

from .inbox import tell
from .models import NearbyCard


async def tell_match(ctx: VoiceContext, pair: Pair) -> None:
    """The same card to both. It is given nothing about where either of them is, or who pressed
    first."""
    # The limits allow one match a day for a pair.
    about, event = uuid5(pair.first, str(pair.second)), f"nearby {day_of(now())}"
    for me, other in ((pair.first, pair.second), (pair.second, pair.first)):
        person_id = await _as_known(ctx, me, other)
        if person_id:
            await tell(ctx, me, NearbyCard(person_id=person_id), about, event)


async def _as_known(ctx: VoiceContext, me: UUID, other: UUID) -> UUID | None:
    return next((p.id for p in await ctx.directory.people(me) if p.user_id == other), None)
