"""What a person sees in their chat. Each card shows how things stand now."""

import asyncio
from datetime import UTC, datetime
from uuid import UUID

from app.features.calls import talks
from app.features.memories.models import TIMES, Fact
from app.features.memories.service import about_times, next_birthday
from app.features.moments import service as moments
from app.features.moments import weekly
from app.features.moments.models import Moment, now
from app.features.moments.place_out import place_out
from app.features.reminders.store import Reminder
from app.features.suggestions.offered import moved_on, offered_for
from app.features.thoughts import service as thoughts
from app.voice.context import VoiceContext
from app.voice.phone import international

from .meetings import length_of, way_of
from .models import (
    CalendarCard,
    CallCard,
    CallOut,
    CancelCard,
    CancelOut,
    Card,
    CardOut,
    ChatMessage,
    Choice,
    DroppedCard,
    DroppedOut,
    HelpCard,
    HelpOut,
    LinkedCard,
    LinkedOut,
    MemoriesCard,
    MemoriesOut,
    MemoryCard,
    MemoryLine,
    MemoryOut,
    MessageOut,
    MomentCard,
    MomentOut,
    MoveCard,
    MoveOut,
    NearbyCard,
    NearbyOut,
    NoTimesCard,
    NoTimesOut,
    PlanCard,
    PlanOut,
    ReminderCard,
    ReminderLine,
    ReminderOut,
    RemindersCard,
    RemindersOut,
    SuggestionsCard,
    TalkedCard,
    TalkedOut,
    ThoughtCard,
    ThoughtCardOut,
    WhoCard,
    WhoOut,
)
from .recall import nickname_of, with_a_call
from .service import is_still_agreed
from .suggest import offered
from .suggestion_card import suggestion_card

_LONG_AGO = datetime.min.replace(tzinfo=UTC)


async def show(ctx: VoiceContext, message: ChatMessage) -> MessageOut:
    [shown] = await show_all(ctx, [message])
    return shown


async def show_all(ctx: VoiceContext, messages: list[ChatMessage]) -> list[MessageOut]:
    """Side by side, as each card can need a few trips to the database."""
    cards = [m.card for m in messages if isinstance(m.card, CallCard | ReminderCard)]
    wanted = list({card.reminder_id for card in cards if card.reminder_id})
    # They all belong to the one person whose chat this is.
    found = await ctx.reminders.some(messages[0].owner_id, wanted) if wanted else []
    reminders = {reminder.id: reminder for reminder in found}
    return await asyncio.gather(*(_show(ctx, message, reminders) for message in messages))


async def _show(
    ctx: VoiceContext, message: ChatMessage, reminders: dict[UUID, Reminder]
) -> MessageOut:
    card = message.card
    return MessageOut(
        id=message.id,
        author=message.author,
        words=message.words,
        voice_url=await _link(ctx, message.voice_path),
        duration_ms=message.duration_ms,
        card=await _card(ctx, message.owner_id, card, reminders) if card else None,
        created_at=message.created_at,
    )


async def _link(ctx: VoiceContext, path: str | None) -> str | None:
    return await ctx.files.link(path) if path else None


async def _card(
    ctx: VoiceContext, me: UUID, card: Card, reminders: dict[UUID, Reminder]
) -> CardOut | None:
    """None when what it was about is gone, such as someone who left the circle."""
    match card:
        case WhoCard():
            people = await ctx.directory.people(me)
            if card.why == "none_planned":
                planned = await with_a_call(ctx, me)
                people = [person for person in people if person.id not in planned] or people
                talked = {p.id: await talks.store().last_talked(me, p.id) for p in people}
                # Those they have not talked to for longest, or never as far as we know, come first.
                people.sort(key=lambda person: talked[person.id] or _LONG_AGO)
            return WhoOut(
                why=card.why,
                name_said=card.request.name_said,
                people=[Choice(person_id=p.id, nickname=p.nickname) for p in people],
            )
        case PlanCard():
            return await _plan(ctx, me, card)
        case NoTimesCard():
            person = await ctx.directory.person(me, card.request.person_id)
            return person and NoTimesOut(nickname=person.nickname, way=way_of(card.request, person))
        case CallCard():
            person = await ctx.directory.person(me, card.person_id)
            if person is None:
                return None
            reminder = reminders.get(card.reminder_id)
            is_kept = reminder and (reminder.state, reminder.at) == ("pending", card.best_time)
            way = "in_person" if card.meeting else "phone"
            return CallOut(
                nickname=person.nickname,
                person_id=person.id,
                nudge_id=card.nudge_id,
                reminder_id=card.reminder_id,
                phone=international(person.phone) or international(person.whatsapp_phone),
                best_time=card.best_time,
                kept_in=("calendar" if card.in_calendar else "reminders") if is_kept else None,
                left_out=card.left_out,
                way=way,
                place=place_out(way, card.meeting, is_asker=True),
            )
        case MomentCard():
            moment = await ctx.moments.get(card.moment_id)
            # While places are on offer, the one asked sees them and never the bare question.
            if moment and moment.other_id == me and (one := await offered_for(ctx, moment)):
                return await suggestion_card(ctx, me, one.id)
            return moment and await _moment(ctx, me, moment)
        case MoveCard() | CancelCard():
            return await _change(ctx, me, card)
        case DroppedCard():
            return await _dropped(ctx, me, card)
        case TalkedCard():
            person = await ctx.directory.person(me, card.person_id)
            return person and TalkedOut(
                nickname=person.nickname,
                person_id=person.id,
                language=person.language,
                answer=card.answer,
                way=card.way,
            )
        case ThoughtCard():
            return await _thought(ctx, me, card)
        case HelpCard():
            return HelpOut(why=card.why)
        case ReminderCard():
            found = reminders.get(card.reminder_id)
            return found and ReminderOut(
                **_line(found), is_due=card.is_due, is_only_once=card.is_only_once
            )
        case RemindersCard():
            found = await ctx.reminders.open(me)
            return RemindersOut(reminders=[ReminderLine(**_line(r)) for r in found])
        case MemoryCard():
            fact = ctx.memories and await ctx.memories.get(me, card.memory_id)
            lines = await _memory_lines(ctx, me, [fact] if fact else [])
            return MemoryOut(
                memory=lines[0] if lines else None,
                is_used_for_times=bool(fact) and fact.kind in TIMES,
                reminds_at=await next_birthday(ctx, fact) if fact else None,
                is_changed=card.is_changed,
            )
        case MemoriesCard():
            person = card.person_id and await ctx.directory.person(me, card.person_id)
            facts = await ctx.memories.about(me, card.person_id) if ctx.memories else []
            return MemoriesOut(
                nickname=person.nickname if person else None,
                to_forget=card.to_forget,
                memories=await _memory_lines(ctx, me, facts),
            )
        case CalendarCard():
            return card
        case SuggestionsCard():
            return await _suggestions(ctx, me, card)
        case NearbyCard():
            person = await ctx.directory.person(me, card.person_id)
            return person and NearbyOut(nickname=person.nickname, person_id=person.id)
        case LinkedCard():
            person = await ctx.directory.person(me, card.person_id)
            return person and LinkedOut(nickname=person.nickname, person_id=person.id)


async def _suggestions(ctx: VoiceContext, me: UUID, card: SuggestionsCard) -> CardOut | None:
    one = ctx.suggestions and await ctx.suggestions.sets.get(card.set_id)
    if one and one.moment_id:
        moment = await ctx.moments.get(one.moment_id)
        # Once moved or cancelled, the meeting itself says how things stand.
        if me in (one.asker_id, one.other_id) and moved_on(one, moment):
            return await _moment(ctx, me, moment)
    return await suggestion_card(ctx, me, card.set_id)


async def _memory_lines(ctx: VoiceContext, me: UUID, facts: list[Fact]) -> list[MemoryLine]:
    """Only those about people who are still in the circle."""
    names = {person.id: person.nickname for person in await ctx.directory.people(me)}
    return [
        MemoryLine(memory_id=fact.id, nickname=names[fact.person_id], words=fact.words)
        for fact in facts
        if fact.person_id in names
    ]


def _line(reminder: Reminder) -> dict:
    return {
        "reminder_id": reminder.id,
        "what": reminder.what,
        "at": reminder.at,
        "next_free": reminder.next_free,
        "state": reminder.state,
        "repeats": reminder.repeats,
    }


async def _plan(ctx: VoiceContext, me: UUID, card: PlanCard) -> PlanOut | None:
    request = card.request
    person = await ctx.directory.person(me, request.person_id)
    if person is None:
        return None
    can_suggest, needs_area = await offered(ctx, me, card, person)
    note = request.voice_id and await ctx.chat.get(me, request.voice_id)
    known = await about_times(ctx, me, person.id) if card.memory_ids else []
    return PlanOut(
        intent=request.intent,
        nickname=person.nickname,
        language=request.language or person.language,
        is_language_asked=request.language is not None,
        has_app=person.user_id is not None,
        minutes=length_of(request) if card.options else None,
        options=card.options,
        way=card.way,
        words_to_send=request.words_to_send,
        voice_url=await _link(ctx, note.voice_path) if note else None,
        voice_ms=note.duration_ms if note else None,
        voice_words=note.words if note else None,
        from_answer=card.from_answer,
        left_out=request.left_out,
        is_apart=request.is_apart,
        is_only_once=request.is_only_once,
        repeats=request.repeats,
        is_again_this_week=card.is_again_this_week,
        # Nothing for one that was forgotten since.
        because=[fact.words for fact in known if fact.id in card.memory_ids],
        place=place_out(card.way, request.meeting, is_asker=True),
        can_suggest=can_suggest,
        needs_area=needs_area,
        places=card.places_at(now()),
    )


async def _moment(ctx: VoiceContext, me: UUID, moment: Moment) -> MomentOut | None:
    is_mine = moment.asker_id == me
    nickname = await nickname_of(ctx, me, moment.asker_id, moment.person_id)
    thought = moment.thought_id and await ctx.thoughts.get(moment.asker_id, moment.thought_id)
    if nickname is None:
        return None
    options = await moments.options_now(ctx, moment)
    still = [moment.chosen_start, *options]
    if moment.state == "agreed":
        state = "agreed"
    elif moment.state == "closed":
        state = "none_suited"
    elif moment.state == "withdrawn":
        state = "cancelled"
    elif moment.state == "suggesting" and moment.is_open:
        state = "out_of_times"
    else:
        state = "asking" if options else "over"
    return MomentOut(
        moment_id=moment.id,
        nickname=nickname,
        is_mine=is_mine,
        has_app=moment.other_id is not None,
        minutes=moment.minutes,
        way=moment.way,
        place=place_out(moment.way, moment.place, is_mine),
        watching=moment.watching,
        state=state,
        round=moment.round,
        # A call that only got longer is still at its time.
        moved_from=moment.moved_from if moment.moved_from not in still else None,
        is_again=bool(moment.refused),
        # A weekly call with the same person says nothing about a meeting, or a film.
        is_weekly=not (moment.is_meeting or moment.watching)
        and await weekly.is_weekly(ctx, moment),
        # No agent ever agrees to a meeting by itself.
        agent_may_agree=not is_mine
        and not moment.is_meeting
        and await ctx.allowed.has(me, moment.asker_id),
        options=options,
        chosen_start=moment.chosen_start,
        join_url=moment.join_url,
        thought=await thoughts.show_receiver(ctx, thought) if thought else None,
        thought_id=thought.id if thought and is_mine else None,
    )


async def _change(ctx: VoiceContext, me: UUID, card: MoveCard | CancelCard) -> CardOut | None:
    moment = await ctx.moments.get(card.moment_id)
    nickname = moment and await nickname_of(ctx, me, moment.asker_id, moment.person_id)
    if not nickname:
        return None
    place = place_out(moment.way, moment.place, moment.asker_id == me)
    if isinstance(card, MoveCard):
        return MoveOut(
            nickname=nickname,
            start=card.start,
            options=card.options,
            from_answer=card.from_answer,
            minutes=card.minutes,
            way=moment.way,
            place=place,
        )
    return CancelOut(
        nickname=nickname,
        has_app=moment.other_id is not None,
        start=moment.chosen_start,
        way=moment.way,
        place=place,
    )


async def _dropped(ctx: VoiceContext, me: UUID, card: DroppedCard) -> CardOut | None:
    moment = await ctx.moments.get(card.moment_id)
    if moment is None:
        return None
    if not is_still_agreed(moment, card):
        return await _moment(ctx, me, moment)
    nickname = await nickname_of(ctx, me, moment.asker_id, moment.person_id)
    return nickname and DroppedOut(
        nickname=nickname,
        has_app=moment.other_id is not None,
        start=moment.chosen_start,
        way=moment.way,
        place=place_out(moment.way, moment.place, moment.asker_id == me),
    )


async def _thought(ctx: VoiceContext, me: UUID, card: ThoughtCard) -> ThoughtCardOut | None:
    # Only the server writes cards, so an owner named in one is someone who sent this.
    thought = await ctx.thoughts.get(card.owner_id, card.thought_id)
    nickname = thought and await nickname_of(ctx, me, thought.owner_id, thought.person_id)
    if not nickname:
        return None
    is_mine = thought.owner_id == me and thought.from_side == "me"
    person = await ctx.directory.person(me, thought.person_id) if is_mine else None
    return ThoughtCardOut(
        nickname=nickname,
        is_mine=is_mine,
        has_app=person is not None and person.user_id is not None,
        thought=await thoughts.show_receiver(ctx, thought),
        # Also for an answer from someone with no app, as it is theirs to delete.
        thought_id=thought.id if thought.owner_id == me else None,
    )
