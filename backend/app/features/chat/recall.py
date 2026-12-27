"""What the chat was about just now, so that "her", "yes" and "I'm busy then" make sense."""

import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID, uuid5

from app.agent.follow_up import Call
from app.features.moments.models import Moment
from app.voice.context import Person, VoiceContext

from .models import (
    CalendarCard,
    CallCard,
    CancelCard,
    Card,
    ChatMessage,
    DroppedCard,
    MemoriesCard,
    MemoryCard,
    MomentCard,
    MoveCard,
    NoTimesCard,
    PlanCard,
    ReminderCard,
    TalkedCard,
    ThoughtCard,
    WhoCard,
)

MESSAGES_TOLD = 6
# A card for each person they named, and never more than this.
MOST_ANSWERS = 4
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
        messages=everything,
    )


def _last_answer(messages: list[ChatMessage]) -> list[ChatMessage]:
    """What the agent last said, which can be a card for each of several people. Only the newest,
    if something else turned up after that answer."""
    if not messages or messages[-1].author == "me":
        return []
    asked = next((m for m in reversed(messages) if m.author == "me"), None)
    answers = [
        m for m in messages if asked and m.id in {answer_id(asked, n) for n in range(MOST_ANSWERS)}
    ]
    if messages[-1] in answers:
        return answers
    return [messages[-1]]


def answer_id(message: ChatMessage, number: int = 0) -> UUID:
    """The same each time, so that a resend finds the answers it already has."""
    return uuid5(message.id, f"answer {number}" if number else "answer")


async def with_a_call(ctx: VoiceContext, me: UUID) -> set[UUID]:
    """The people in their circle they have a call with that is agreed and still ahead."""
    found = [await person_in(ctx, me, moment) for moment in await ctx.moments.agreed(me)]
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
    """The calls that these messages are about, each asked for once."""
    ids = list({m.card.moment_id for m in messages if isinstance(m.card, ABOUT_A_CALL)})
    return dict(zip(ids, await asyncio.gather(*map(ctx.moments.get, ids)), strict=True))


def _moment_of(known: dict[UUID, Moment | None], me: UUID, card: Card | None) -> Moment | None:
    moment = known.get(card.moment_id) if isinstance(card, ABOUT_A_CALL) else None
    return moment if moment and me in (moment.asker_id, moment.other_id) else None


async def _person_of(
    ctx: VoiceContext, me: UUID, card: Card | None, moment: Moment | None
) -> Person | None:
    match card:
        case MomentCard() | MoveCard() | CancelCard() | DroppedCard():
            return moment and await person_in(ctx, me, moment)
        case PlanCard() | NoTimesCard() | WhoCard():
            person_id = card.request.person_id
        case CallCard() | TalkedCard() | MemoryCard() | MemoriesCard():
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
            return f"Shall I move the call with {name} to one of {_times(card.options, zone)}?"
        case CancelCard():
            return f"Shall I cancel the call with {name}?"
        case DroppedCard():
            return (
                f"You deleted the call with {name} from your calendar. Shall I cancel it, find"
                " another time, or keep it?"
            )
        case MomentCard():
            return f"{name}: {_status(moment, me, zone)}" if moment else "That call is gone."
        case NoTimesCard():
            return f"I found no time with {name} then."
        case CallCard():
            return f"You could phone {name}."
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


def _status(moment: Moment, me: UUID, zone) -> str:
    if moment.state == "agreed":
        return f"agreed for {_time(moment.chosen_start, zone)}"
    if moment.state in ("closed", "withdrawn"):
        return "called off"
    if moment.state == "suggesting":
        return "asked, and no time suits both yet"
    who = "the person asked them" if moment.asker_id == me else "they asked the person"
    return f"{who}, no answer yet, on offer: {_times(moment.options, zone)}"


def _times(times: list[datetime], zone) -> str:
    return "; ".join(_time(start, zone) for start in times)


def _time(start: datetime, zone) -> str:
    local = start.astimezone(zone)
    # Not %-d: Windows has no flag for a day without its leading zero.
    return f"{local:%A} {local.day} {local:%B at %H:%M}"
