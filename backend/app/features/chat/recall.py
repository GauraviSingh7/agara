"""What the chat was about just now, so that "her", "yes" and "I'm busy then" make sense."""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid5

from app.agent.follow_up import Call
from app.features.moments.models import Moment, now
from app.features.suggestions.sets import SuggestionSet
from app.voice.context import Person, VoiceContext

from .models import (
    CalendarCard,
    CallCard,
    CancelCard,
    Card,
    ChatMessage,
    DroppedCard,
    LinkedCard,
    MemoriesCard,
    MemoryCard,
    MomentCard,
    MoveCard,
    NearbyCard,
    NoTimesCard,
    PlanCard,
    ReminderCard,
    SuggestionsCard,
    TalkedCard,
    ThoughtCard,
    WhoCard,
)

MESSAGES_TOLD = 6
# The most cards that answer one message.
MOST_CARDS = 5
LONGEST_TOLD = 200
ABOUT_A_CALL = MomentCard | MoveCard | CancelCard | DroppedCard


@dataclass(frozen=True)
class Recall:
    # The last few messages, oldest first, in a line each.
    conversation: list[str]
    # Calls that are agreed or asked for and still ahead, the one talked about last first.
    calls: list[Call]
    last_person: Person | None
    # What the agent offered to do in its last message, if it still waits for a yes.
    proposed: ChatMessage | None
    # The same answer proposed more than one thing.
    are_several: bool = False
    # A question from the other person that was shown last, and that waits for this one's answer.
    asks_me: Moment | None = None
    # "Did you two talk?" was shown last, and has no answer yet.
    asks_talked: UUID | None = None
    # A "no" can say something about what was shown last, such as that no time suits.
    may_be_answered: bool = False
    # Places were shown last, and wait for a tap.
    shows_places: SuggestionsCard | None = None
    # Everything read from the chat for this, oldest first.
    messages: list[ChatMessage] = field(default_factory=list)


async def recall(ctx: VoiceContext, me: UUID, before: ChatMessage | None = None) -> Recall:
    everything, agreed, profile = await asyncio.gather(
        ctx.chat.latest(me), ctx.moments.agreed(me), ctx.directory.profile(me)
    )
    messages = [m for m in everything if before is None or m.created_at < before.created_at]
    zone = profile.time_zone
    known = await _moments_in(ctx, messages)

    found: dict[UUID, Moment] = {}
    last_person = None
    for message in reversed(messages):
        moment = _moment_of(known, me, message.card)
        if moment:
            found.setdefault(moment.id, moment)
        last_person = last_person or await _person_of(ctx, me, message.card, moment)
    for moment in agreed:
        found.setdefault(moment.id, moment)

    calls = []
    for moment in found.values():
        person = await person_in(ctx, me, moment)
        if person and moment.is_ahead:
            calls.append(Call(moment.id, person.nickname, _status(moment, me, zone)))

    lines = []
    for message in messages[-MESSAGES_TOLD:]:
        if message.author == "me":
            lines.append(f"Person: {(message.words or 'a voice note')[:LONGEST_TOLD]}")
        else:
            lines.append(f"You: {await _told(ctx, known, me, message.card, zone)}")
    waiting = [m for m in _last_answer(messages) if _waits(m.card)]
    last = messages[-1].card if messages else None
    moment = _moment_of(known, me, last)
    is_talked = isinstance(last, TalkedCard) and last.answer is None
    is_asked = isinstance(last, MomentCard) and moment and moment.state == "asking"
    return Recall(
        lines,
        calls,
        last_person,
        proposed=waiting[-1] if waiting else None,
        are_several=len(waiting) > 1,
        asks_me=moment if is_asked and moment.other_id == me and moment.is_open else None,
        asks_talked=messages[-1].id if is_talked else None,
        may_be_answered=is_asked or isinstance(last, DroppedCard | MoveCard | NoTimesCard),
        shows_places=last if await _waits_for_a_tap(ctx, last) else None,
        messages=everything,
    )


async def _waits_for_a_tap(ctx: VoiceContext, card: Card | None) -> bool:
    one = await _set_of(ctx, card)
    return one is not None and one.state_at(now()) in ("made", "sent")


async def _set_of(ctx: VoiceContext, card: Card | None) -> SuggestionSet | None:
    if not isinstance(card, SuggestionsCard) or ctx.suggestions is None:
        return None
    return await ctx.suggestions.sets.get(card.set_id)


def _last_answer(messages: list[ChatMessage]) -> list[ChatMessage]:
    """What the agent last said, which can be a card for each of several people. Only the newest,
    if something else turned up after that answer."""
    if not messages or messages[-1].author == "me":
        return []
    asked = next((m for m in reversed(messages) if m.author == "me"), None)
    answers = [
        m for m in messages if asked and m.id in {answer_id(asked, n) for n in range(MOST_CARDS)}
    ]
    if messages[-1] in answers:
        return answers
    return [messages[-1]]


def answer_id(message: ChatMessage, number: int = 0) -> UUID:
    """The same each time, so that a resend finds the answers it already has."""
    return uuid5(message.id, f"answer {number}" if number else "answer")


async def nickname_of(ctx: VoiceContext, me: UUID, owner_id: UUID, person_id: UUID) -> str | None:
    """The other person in something of `owner_id`'s, by the name this person uses for them."""
    if owner_id == me:
        person = await ctx.directory.person(me, person_id)
        return person.nickname if person else None
    for person in await ctx.directory.people(me):
        if person.user_id == owner_id:
            return person.nickname
    return (await ctx.directory.profile(owner_id)).name


async def with_a_call(ctx: VoiceContext, me: UUID) -> set[UUID]:
    """The people in their circle they have a call with that is agreed and still ahead."""
    ahead = [moment for moment in await ctx.moments.agreed(me) if moment.is_ahead]
    found = [await person_in(ctx, me, moment) for moment in ahead]
    return {person.id for person in found if person}


async def person_in(ctx: VoiceContext, me: UUID, moment: Moment) -> Person | None:
    """The other person, in this person's own circle."""
    if moment.asker_id == me:
        return await ctx.directory.person(me, moment.person_id)
    people = await ctx.directory.people(me)
    return next((p for p in people if p.user_id == moment.asker_id), None)


def _waits(card: Card | None) -> bool:
    return isinstance(card, PlanCard | CancelCard) or (
        isinstance(card, MoveCard) and bool(card.options)
    )


async def _moments_in(ctx: VoiceContext, messages: list[ChatMessage]) -> dict[UUID, Moment | None]:
    """The calls and meetings that these messages are about, each asked for once."""
    about = {key: message.card for message in messages if (key := _key_of(message.card))}
    found = await asyncio.gather(*(_read_moment(ctx, card) for card in about.values()))
    return dict(zip(about, found, strict=True))


async def _read_moment(ctx: VoiceContext, card: Card) -> Moment | None:
    if isinstance(card, ABOUT_A_CALL):
        return await ctx.moments.get(card.moment_id)
    # A set that was sent is a meeting too, so "cancel it" and "I'm busy then" find it.
    one = await _set_of(ctx, card)
    return await ctx.moments.get(one.moment_id) if one and one.moment_id else None


def _key_of(card: Card | None) -> UUID | None:
    if isinstance(card, ABOUT_A_CALL):
        return card.moment_id
    return card.set_id if isinstance(card, SuggestionsCard) else None


def _moment_of(known: dict[UUID, Moment | None], me: UUID, card: Card | None) -> Moment | None:
    moment = known.get(_key_of(card))
    return moment if moment and me in (moment.asker_id, moment.other_id) else None


async def _person_of(
    ctx: VoiceContext, me: UUID, card: Card | None, moment: Moment | None
) -> Person | None:
    match card:
        case MomentCard() | MoveCard() | CancelCard() | DroppedCard():
            return moment and await person_in(ctx, me, moment)
        case SuggestionsCard():
            if moment:
                return await person_in(ctx, me, moment)
            person_id = card.request and card.request.person_id
        case PlanCard() | NoTimesCard() | WhoCard():
            person_id = card.request.person_id
        case (
            CallCard() | TalkedCard() | MemoryCard() | MemoriesCard() | NearbyCard() | LinkedCard()
        ):
            person_id = card.person_id
        case ThoughtCard():
            thought = await ctx.thoughts.get(card.owner_id, card.thought_id)
            if thought and thought.owner_id != me:
                people = await ctx.directory.people(me)
                return next((p for p in people if p.user_id == thought.owner_id), None)
            person_id = thought and thought.person_id
        case _:
            return None
    return person_id and await ctx.directory.person(me, person_id)


async def _told(
    ctx: VoiceContext, known: dict[UUID, Moment | None], me: UUID, card: Card | None, zone
) -> str:
    moment = _moment_of(known, me, card)
    person = await _person_of(ctx, me, card, moment)
    name = person.nickname if person else "someone"
    match card:
        case PlanCard():
            times = f" at one of these times: {_times(card.options, zone)}" if card.options else ""
            return f"Shall I ask {name}{times}? Not sent yet."
        case MoveCard():
            if not card.options:
                return f"I found no other time with {name} then."
            times = _times(card.options, zone)
            return f"Shall I move the {_kind(moment)} with {name} to one of {times}?"
        case CancelCard():
            return f"Shall I cancel the {_kind(moment)} with {name}?"
        case DroppedCard():
            return (
                f"You deleted the {_kind(moment)} with {name} from your calendar. Shall I"
                " cancel it, find another time, or keep it?"
            )
        case MomentCard():
            return f"{name}: {_status(moment, me, zone)}" if moment else "That call is gone."
        case NoTimesCard():
            return f"I found no time with {name} then."
        case CallCard():
            return f"You could phone {name}."
        case SuggestionsCard():
            return f"Places to meet {name}, to choose from on the card."
        case NearbyCard():
            return f"You and {name} are both up for a plan."
        case LinkedCard():
            return f"{name} answered your invite, and you two are linked now."
        case TalkedCard():
            return f"Did you and {name} talk?"
        case WhoCard():
            return "Who do you mean?"
        case ThoughtCard():
            return f"A message between you and {name}."
        case ReminderCard():
            return "I keep a reminder for you."
        case MemoryCard():
            return f"I will remember that about {name}."
        case MemoriesCard():
            return "This is what I remember."
        case CalendarCard():
            return "This is in your calendar."
    return "I did not understand that."


def _kind(moment: Moment | None) -> str:
    return "meeting" if moment and moment.is_meeting else "call"


def _status(moment: Moment, me: UUID, zone) -> str:
    """The AI reads this. The place is never in it, as the other person may have typed it."""
    # "agreed" stays the first word, which `follow_up.py` looks for.
    to_meet = " to meet in person" if moment.is_meeting else ""
    if moment.state == "agreed":
        return f"agreed{to_meet} for {_time(moment.chosen_start, zone)}"
    if moment.state in ("closed", "withdrawn"):
        return "called off"
    if moment.state == "suggesting":
        return "asked, and no time suits both yet"
    who = "the person asked them" if moment.asker_id == me else "they asked the person"
    return f"{who}{to_meet}, no answer yet, on offer: {_times(moment.options, zone)}"


def _times(times: list[datetime], zone) -> str:
    return "; ".join(_time(start, zone) for start in times)


def _time(start: datetime, zone) -> str:
    local = start.astimezone(zone)
    # Not %-d: Windows has no flag for a day without its leading zero.
    return f"{local:%A} {local.day} {local:%B at %H:%M}"
