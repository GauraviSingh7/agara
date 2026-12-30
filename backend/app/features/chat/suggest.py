""" "Find us a place": from the plan to meet, to the cards with places.

The search takes under a minute, so the tap is answered at once, with the card saying that we are
looking, and the rest is done behind it. Whatever stops it, the card then says only that nothing
was found.
"""

import logging
from uuid import UUID

from app.features.moments import service as moments
from app.features.moments.models import TRAVEL, Window, now
from app.features.nearby.consent import has_linked_back
from app.features.places.models import INDIA
from app.features.suggestions import service as suggestions
from app.voice.budget import spending_for
from app.voice.context import Person, VoiceContext
from app.voice.errors import NotFound, Refused

from .meetings import windows_of
from .models import ChatMessage, PlanCard, SuggestionsCard

log = logging.getLogger("agara.places")

NOT_HERE = "I can find places for a meeting whose place is still open."


async def offered(ctx: VoiceContext, me: UUID, card: PlanCard, person: Person) -> tuple[bool, bool]:
    """Whether "Find us a place" is offered, and whether their area has to be asked for first.

    Offered for a meeting with no place, between two who have both linked, where places are set up
    and the person has a search left today.
    """
    kept = ctx.suggestions
    if not (kept and kept.finder and _wants_a_place(card) and person.user_id):
        return False, False
    if not await has_linked_back(ctx.directory, me, person.user_id):
        return False, False
    if not await kept.searches.has_left(me, _today()):
        return False, False
    try:
        has_home = (await kept.tastes.get(me)).has_home
    except Exception:  # noqa: BLE001
        # What we can't open has to be said again, and a card must still show.
        has_home = False
    return True, not has_home


async def suggest(ctx: VoiceContext, me: UUID, message_id: UUID) -> tuple[ChatMessage, bool]:
    """Start looking for places for the plan on this card. True if `look` has to run.

    Nothing reaches the other person. After a search that found nothing, it can be tried again.
    """
    message = await ctx.chat.get(me, message_id)
    if message is None:
        raise NotFound("We can't find that message.")
    card, kept = message.card, ctx.suggestions
    if isinstance(card, SuggestionsCard):
        return message, False  # a second tap
    if not (isinstance(card, PlanCard) and _wants_a_place(card)):
        raise Refused(NOT_HERE)
    if card.places_at(now()) == "looking":
        return message, False
    if not (kept and kept.finder):
        raise Refused(suggestions.NOT_YET)
    person = await ctx.directory.person(me, card.request.person_id)
    if person is None:
        raise NotFound("That person isn't in your circle.")
    await suggestions.may_ask(ctx.directory, kept.tastes, kept.sets, me, person.id, now())
    if not await kept.searches.has_left(me, _today()):
        raise Refused(suggestions.TOO_MANY)
    looking = card.model_copy(update={"places": "looking", "looking_since": now()})
    started = await ctx.chat.swap_card(me, message_id, card, looking)
    return await ctx.chat.get(me, message_id), started


async def look(ctx: VoiceContext, me: UUID, message_id: UUID) -> None:
    """The search itself, run behind the answer to the tap."""
    message = await ctx.chat.get(me, message_id)
    card = message and message.card
    if not (isinstance(card, PlanCard) and card.places == "looking"):
        return
    try:
        set_id = await _search(ctx, me, message_id, card)
    except Refused:
        set_id = None
    except Exception as error:  # noqa: BLE001
        # Only the kind of error: its message could hold an area or a need.
        log.error("looking for places failed: %s", type(error).__name__)
        set_id = None
    # Each of these does nothing if the card changed while we looked, as then nobody wants it.
    if set_id is None:
        nothing = card.model_copy(update={"places": "none"})
        await ctx.chat.swap_card(me, message_id, card, nothing)
        return
    done = SuggestionsCard(set_id=set_id, request=card.request)
    if not await ctx.chat.swap_card(me, message_id, card, done):
        await drop(ctx, me, set_id)


async def _search(ctx: VoiceContext, me: UUID, message_id: UUID, card: PlanCard) -> UUID | None:
    """The set of places made for this plan, or None."""
    kept = ctx.suggestions
    person = await ctx.directory.person(me, card.request.person_id)
    if person is None:
        return None
    # Looked at first, so that nothing is paid for when there is no time to meet.
    windows = await _both_free(ctx, me, person, card)
    if not windows:
        return None
    search = await suggestions.what_to_search(
        ctx.directory, kept.tastes, kept.sets, me, person.id, now()
    )
    if search is None or not await kept.searches.claim(me, _today()):
        return None
    with spending_for(me):
        places = await kept.finder.find(search)
    message = await ctx.chat.get(me, message_id)
    if not places or message.card != card:
        return None
    view = await suggestions.make(
        ctx.directory,
        kept.tastes,
        kept.sets,
        places,
        me,
        person.id,
        windows,
        request_id=message_id,
    )
    return view.id


async def drop(ctx: VoiceContext, me: UUID, set_id: UUID) -> bool:
    """Close a set that was never sent. False if it was."""
    if ctx.suggestions is None:
        return False
    one = await ctx.suggestions.sets.get(set_id)
    if one is None or one.asker_id != me or one.state != "made":
        return False
    return await ctx.suggestions.sets.move(one.closed_at(now()), "made")


def _today():
    return now().astimezone(INDIA).date()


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
        return []
    zone = (await ctx.directory.profile(me)).time_zone
    wished = windows_of(card.request, now().astimezone(zone))
    free = await moments.free_for(
        ctx, me, wished, keeps_quiet=not card.request.when.at, travel=TRAVEL
    )
    if free:
        free = await moments.free_for(ctx, other, free, travel=TRAVEL)
    return [Window(w.start - TRAVEL, w.end + TRAVEL) for w in free]
