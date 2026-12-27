"""What a person sees in their chat. Each card shows how things stand now."""

import asyncio
from datetime import UTC, datetime
from uuid import UUID

from app.features.calls import talks
from app.features.memories.models import Fact
from app.features.memories.service import about_times, next_birthday
from app.features.moments import service as moments
from app.features.moments import weekly
from app.features.moments.models import Moment
from app.features.reminders.store import Reminder
from app.features.thoughts import service as thoughts
from app.voice.context import VoiceContext
from app.voice.phone import international

from .models import (
    USUAL_MINUTES,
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
    NoTimesCard,
    NoTimesOut,
    PlanCard,
    PlanOut,
    ReminderCard,
    ReminderLine,
    ReminderOut,
    RemindersCard,
    RemindersOut,
    TalkedCard,
    TalkedOut,
    ThoughtCard,
    ThoughtCardOut,
    WhoCard,
    WhoOut,
)
from .recall import with_a_call
from .service import is_still_agreed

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
            return person and NoTimesOut(
                nickname=person.nickname, is_in_person=card.request.is_in_person
            )
        case CallCard():
            person = await ctx.directory.person(me, card.person_id)
            if person is None:
                return None
            reminder = reminders.get(card.reminder_id)
            is_kept = reminder and (reminder.state, reminder.at) == ("pending", card.best_time)
            return CallOut(
                nickname=person.nickname,
                person_id=person.id,
                nudge_id=card.nudge_id,
                reminder_id=card.reminder_id,
                phone=international(person.phone) or international(person.whatsapp_phone),
                best_time=card.best_time,
                kept_in=("calendar" if card.in_calendar else "reminders") if is_kept else None,
                left_out=card.left_out,
                is_in_person=card.is_in_person,
            )
        case MomentCard():
            moment = await ctx.moments.get(card.moment_id)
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
                is_used_for_times=bool(fact) and fact.kind != "note",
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
        "state": reminder.state,
        "repeats": reminder.repeats,
    }


async def _plan(ctx: VoiceContext, me: UUID, card: PlanCard) -> PlanOut | None:
    request = card.request
    person = await ctx.directory.person(me, request.person_id)
    if person is None:
        return None
    note = request.voice_id and await ctx.chat.get(me, request.voice_id)
    known = await about_times(ctx, me, person.id) if card.memory_ids else []
    return PlanOut(
        intent=request.intent,
        nickname=person.nickname,
        language=person.language,
        has_app=person.user_id is not None,
        minutes=(request.minutes or USUAL_MINUTES) if card.options else None,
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
        is_in_person=request.is_in_person,
    )


async def _moment(ctx: VoiceContext, me: UUID, moment: Moment) -> MomentOut | None:
    is_mine = moment.asker_id == me
    nickname = await _nickname(ctx, me, moment.asker_id, moment.person_id)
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
        state=state,
        round=moment.round,
        # A call that only got longer is still at its time.
        moved_from=moment.moved_from if moment.moved_from not in still else None,
        is_again=bool(moment.refused),
        is_weekly=await weekly.is_weekly(ctx, moment),
        agent_may_agree=not is_mine and await ctx.allowed.has(me, moment.asker_id),
        options=options,
        chosen_start=moment.chosen_start,
        join_url=moment.join_url,
        thought=await thoughts.show_receiver(ctx, thought) if thought else None,
        thought_id=thought.id if thought and is_mine else None,
    )


async def _change(ctx: VoiceContext, me: UUID, card: MoveCard | CancelCard) -> CardOut | None:
    moment = await ctx.moments.get(card.moment_id)
    nickname = moment and await _nickname(ctx, me, moment.asker_id, moment.person_id)
    if not nickname:
        return None
    if isinstance(card, MoveCard):
        return MoveOut(
            nickname=nickname,
            start=card.start,
            options=card.options,
            from_answer=card.from_answer,
            minutes=card.minutes,
        )
    return CancelOut(
        nickname=nickname, has_app=moment.other_id is not None, start=moment.chosen_start
    )


async def _dropped(ctx: VoiceContext, me: UUID, card: DroppedCard) -> CardOut | None:
    moment = await ctx.moments.get(card.moment_id)
    if moment is None:
        return None
    if not is_still_agreed(moment, card):
        return await _moment(ctx, me, moment)
    nickname = await _nickname(ctx, me, moment.asker_id, moment.person_id)
    return nickname and DroppedOut(
        nickname=nickname, has_app=moment.other_id is not None, start=moment.chosen_start
    )


async def _thought(ctx: VoiceContext, me: UUID, card: ThoughtCard) -> ThoughtCardOut | None:
    # Only the server writes cards, so an owner named in one is someone who sent this.
    thought = await ctx.thoughts.get(card.owner_id, card.thought_id)
    nickname = thought and await _nickname(ctx, me, thought.owner_id, thought.person_id)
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


async def _nickname(ctx: VoiceContext, me: UUID, owner_id: UUID, person_id: UUID) -> str | None:
    """The other person in something of `owner_id`'s, by the name this person uses for them."""
    if owner_id == me:
        person = await ctx.directory.person(me, person_id)
        return person.nickname if person else None
    for person in await ctx.directory.people(me):
        if person.user_id == owner_id:
            return person.nickname
    return (await ctx.directory.profile(owner_id)).name
