"""The `Meetings` protocol on top of moments: a set sent becomes one meeting in person."""

from app.features.chat.inbox import tell
from app.features.chat.models import SuggestionsCard
from app.features.moments import service as moments
from app.features.moments.models import TRAVEL, Moment, Place, Window, expiry_of
from app.voice.context import VoiceContext
from app.voice.errors import Refused

from .meetings import Offer, Picked
from .service import GONE


class MomentMeetings:
    def __init__(self, ctx: VoiceContext):
        self._ctx = ctx

    async def offer(self, offer: Offer) -> None:
        # Not `moments.ask`: the card with the places goes instead of the ordinary question, and
        # their agent has nothing to drop, as both calendars were read before the places were.
        moment = Moment(
            id=offer.moment_id,
            asker_id=offer.asker_id,
            person_id=offer.person_id,
            other_id=offer.other_id,
            minutes=offer.minutes,
            way="in_person",
            place=Place("open"),
            # The set's windows include the ways there and back, and a meeting's don't.
            windows=[Window(w.start + TRAVEL, w.end - TRAVEL) for w in offer.windows],
            options=list(offer.options),
            expires_at=expiry_of(list(offer.options)),
        )
        await self._ctx.moments.add(moment)
        card = SuggestionsCard(set_id=offer.set_id)
        await tell(self._ctx, offer.other_id, card, offer.moment_id, "asked")

    async def settle(self, picked: Picked) -> None:
        moment = await self._ctx.moments.get(picked.moment_id)
        if moment is None:
            raise Refused(GONE)
        place = Place("named", picked.place_name)
        wanted = ("agreed", picked.start, place)
        if (moment.state, moment.chosen_start, moment.place) == wanted:
            return
        if moment.round != 1 or not moment.is_open:
            raise Refused(GONE)
        done = await moments.answer(
            self._ctx, moment, picked.start, at_place=(place, picked.minutes)
        )
        if (done.state, done.chosen_start, done.place) != wanted:
            raise Refused(GONE)

    async def decline(self, moment_id, user_id) -> None:
        moment = await self._ctx.moments.get(moment_id)
        if moment is None or user_id != moment.other_id or moment.round != 1:
            return
        await self._ctx.moments.close(moment_id)
        # The asker hears only "no", on the card with the places.
        one = await self._ctx.suggestions.sets.of_moment(moment_id)
        await tell(self._ctx, moment.asker_id, SuggestionsCard(set_id=one.id), moment_id, "no")
