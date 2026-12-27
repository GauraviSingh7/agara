"""Whether a meeting is still the one that places were offered for. The one rule for it.

While places are on offer, the meeting is answered by picking one, never by a bare time. Moving,
cancelling or turning it down needs no extra step to close the set: the meeting itself shows that
it has moved on.
"""

from uuid import UUID

from app.features.moments.models import Moment, now
from app.voice.context import VoiceContext

from .sets import SuggestionSet


def moved_on(one: SuggestionSet, moment: Moment | None) -> bool:
    """Whether the meeting was changed by one of the ordinary ways, so that the set no longer says
    how things stand. False before there is a meeting."""
    if moment is None:
        return False
    if one.answer == "yes":
        return (moment.state, moment.chosen_start) != ("agreed", one.chosen_start)
    if one.answer:
        return False
    # The first round of asking is the one the set was made for.
    return (moment.state, moment.round) != ("asking", 1)


async def offered_for(ctx: VoiceContext, moment: Moment) -> SuggestionSet | None:
    """The set waiting for an answer about this meeting, if there is one."""
    if ctx.suggestions is None or not moment.is_meeting:
        return None
    one = await ctx.suggestions.sets.of_moment(moment.id)
    if one is None or one.state_at(now()) != "sent" or moved_on(one, moment):
        return None
    return one


async def changed_since(ctx: VoiceContext, one: SuggestionSet, user_id: UUID) -> bool:
    """For the person asked, about to answer a set: whether the meeting changed meanwhile."""
    if user_id != one.other_id or one.state != "sent":
        return False
    return moved_on(one, await ctx.moments.get(one.moment_id))
