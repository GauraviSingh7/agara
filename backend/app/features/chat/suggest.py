""" "Find us a place": from the plan to meet, to the cards with places."""

from uuid import UUID

from app.features.moments import service as moments
from app.features.moments.models import TRAVEL, Window, now
from app.features.nearby.consent import has_linked_back
from app.features.places.rules import today_in_india, usable
from app.features.suggestions import service as suggestions
from app.voice.context import Person, VoiceContext
from app.voice.errors import NotFound, Refused

from .meetings import windows_of
from .models import ChatMessage, PlanCard, SuggestionsCard

NOT_HERE = "I can find places for a meeting whose place is still open."


async def can_suggest(ctx: VoiceContext, me: UUID, card: PlanCard, person: Person) -> bool:
    """Whether "Find us a place" is offered: a meeting with no place, between two who have both
    linked, and at least one place we may suggest."""
    if ctx.suggestions is None or not _wants_a_place(card) or person.user_id is None:
        return False
    today = today_in_india()
    if not any(usable(place, today) for place in ctx.suggestions.places):
        return False
    return await has_linked_back(ctx.directory, me, person.user_id)


async def suggest(ctx: VoiceContext, me: UUID, message_id: UUID) -> ChatMessage:
    """Turn the plan on this card into places to look at. Nothing reaches the other person."""
    message = await ctx.chat.get(me, message_id)
    if message is None:
        raise NotFound("We can't find that message.")
    card = message.card
    if isinstance(card, SuggestionsCard):
        return message  # a second tap
    if ctx.suggestions is None or not isinstance(card, PlanCard) or not _wants_a_place(card):
        raise Refused(NOT_HERE)
    person = await ctx.directory.person(me, card.request.person_id)
    if person is None:
        raise NotFound("That person isn't in your circle.")
    view = await suggestions.make(
        ctx.directory,
        ctx.suggestions.tastes,
        ctx.suggestions.sets,
        ctx.suggestions.places,
        me,
        person.id,
        await _both_free(ctx, me, person, card),
        # So that two taps make one set.
        request_id=message_id,
    )
    done = SuggestionsCard(set_id=view.id, request=card.request)
    await ctx.chat.set_card(me, message_id, done)
    return await ctx.chat.get(me, message_id)


async def drop(ctx: VoiceContext, me: UUID, set_id: UUID) -> bool:
    """Close a set that was never sent. False if it was."""
    if ctx.suggestions is None:
        return False
    one = await ctx.suggestions.sets.get(set_id)
    if one is None or one.asker_id != me or one.state != "made":
        return False
    return await ctx.suggestions.sets.move(one.closed_at(now()), "made")


def _wants_a_place(card: PlanCard) -> bool:
    meeting = card.request.meeting
    return bool(card.way == "in_person" and card.options and meeting and meeting.kind == "open")


async def _both_free(ctx: VoiceContext, me: UUID, person: Person, card: PlanCard) -> list[Window]:
    """The time they said would do, where both are free, with the way there and back around it.

    Calendars, other plans and quiet hours are looked at here, once. The engine takes the two
    trips off again, so they are not counted twice.
    """
    other = person.user_id
    if other is None or not await has_linked_back(ctx.directory, me, other):
        return []  # nobody to look up, and `make` says why
    zone = (await ctx.directory.profile(me)).time_zone
    wished = windows_of(card.request, now().astimezone(zone))
    free = await moments.free_for(
        ctx, me, wished, keeps_quiet=not card.request.when.at, travel=TRAVEL
    )
    if free:
        free = await moments.free_for(ctx, other, free, travel=TRAVEL)
    return [Window(w.start - TRAVEL, w.end + TRAVEL) for w in free]
