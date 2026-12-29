"""Answers that need no AI, or only a little: small talk, "what did Riya say?", and changing a
reminder or the length of a call. See `app/agent/everyday.py` for the words."""

from dataclasses import replace
from datetime import datetime, timedelta
from uuid import UUID, uuid5

from app.agent.errands import time_in
from app.agent.everyday import (
    new_length,
    reminder_change,
    small_talk,
    stops_weekly,
    what_they_ask,
)
from app.agent.names import one_named
from app.agent.plain_words import PRONOUNS, known_words, split_words
from app.agent.times import When, time_to_remind
from app.agent.understand import LONGEST, SHORTEST, Request
from app.features.moments import agents, weekly
from app.features.moments.models import Moment, now
from app.features.reminders.mine import put_in_calendar, remove
from app.features.reminders.store import Reminder
from app.features.thoughts.models import Thought
from app.voice.context import Person, VoiceContext
from app.voice.sarvam import SpeechError

from .models import (
    Card,
    ChatMessage,
    HelpCard,
    MomentCard,
    MoveCard,
    ReminderCard,
    RemindersCard,
    ThoughtCard,
    WhoCard,
)
from .recall import Recall, person_in

# Words in "cancel the milk reminder" that don't say which one.
_NOT_THE_THING = {"reminder", "reminders", "cancel", "delete", "remove", "move", "change", "shift"}
_NOT_THE_THING |= {"the", "my", "to", "about", "for", "of", "on", "at", "a", "and", "please", "it"}
_NOT_THE_THING |= {"ka", "ki", "ke", "ko", "wala", "wali", "का", "की", "के", "को", "वाला"}


async def quick_answer(
    ctx: VoiceContext,
    mine: ChatMessage,
    here: datetime,
    people: list[Person],
    before: Recall,
    is_open: bool,
) -> Card | None:
    """None when the words need a closer look. `is_open` is when a new plan waits for an answer,
    which "make it 45 minutes" is then about."""
    said, me = mine.words, mine.owner_id
    if kind := small_talk(said):
        return HelpCard(why=kind)
    named = one_named(said, people)
    if stops_weekly(said) and (moment := await _weekly_call(ctx, me, named, before)):
        await weekly.stop(ctx, moment)
        return HelpCard(why="weekly_stopped")
    if change := reminder_change(said):
        return await _change_reminder(ctx, mine, change, here)
    match what_they_ask(said):
        case "what_they_said":
            points_back = bool(split_words(said) & (PRONOUNS | {"she", "he", "they"}))
            person = named or (before.last_person if points_back else None)
            return await _last_words_of(ctx, me, person)
        case "whom_to_call" if people:
            return WhoCard(why="none_planned", request=Request())
        case "next_call" if named is None:
            coming = [m for m in await ctx.moments.agreed(me) if m.is_ahead]
            if not coming:
                return HelpCard(why="no_calls")
            return MomentCard(moment_id=min(coming, key=lambda m: m.chosen_start).id)
    if (minutes := new_length(said)) and (named or not is_open):
        return await _change_length(ctx, me, minutes, named, before)
    return None


async def _last_words_of(ctx: VoiceContext, me: UUID, person: Person | None) -> Card:
    """The last thing that arrived from this person, or from anyone."""
    for message in reversed(await ctx.chat.latest(me)):
        card = message.card
        if isinstance(card, MomentCard):
            moment = await ctx.moments.get(card.moment_id)
            if not moment or moment.asker_id == me or moment.thought_id is None:
                continue
            # What they wrote along with their question.
            card = ThoughtCard(thought_id=moment.thought_id, owner_id=moment.asker_id)
        if not isinstance(card, ThoughtCard):
            continue
        thought = await ctx.thoughts.get(card.owner_id, card.thought_id)
        if thought is None or (thought.owner_id == me and thought.from_side == "me"):
            continue
        if person is None or _is_from(person, thought, me):
            return card
    return HelpCard(why="no_message")


def _is_from(person: Person, thought: Thought, me: UUID) -> bool:
    if thought.owner_id == me:
        # A guest's answer belongs to whoever sent the link.
        return thought.person_id == person.id
    return thought.owner_id == person.user_id


async def _change_reminder(
    ctx: VoiceContext, mine: ChatMessage, change: str, here: datetime
) -> Card:
    found = _which(await ctx.reminders.open(mine.owner_id), mine.words)
    if found is None:
        # They see the list, and can tick off or name the one they mean.
        return RemindersCard()
    if change == "remove":
        await remove(ctx, mine.owner_id, found.id)
        return ReminderCard(reminder_id=found.id)
    if ctx.reader is None:
        raise SpeechError("no_key")
    when, minutes = await time_in(ctx.reader, mine.words, here)
    at = here + timedelta(minutes=minutes) if minutes else moved(found, when, here)
    if at is None:
        return ReminderCard(reminder_id=found.id)
    if at <= here:
        return HelpCard(why="time_passed")
    if found.state == "pending":
        changed = replace(found, at=at, next_free=False)
    else:
        # It has rung already, so this is a new one in its place, for the same person.
        changed = Reminder(
            id=uuid5(mine.id, "reminder"),
            owner_id=mine.owner_id,
            what=found.what,
            at=at,
            person_id=found.person_id,
        )
        await ctx.reminders.set_state(mine.owner_id, found.id, "done")
    await ctx.reminders.save(changed)
    await put_in_calendar(ctx, changed)
    return ReminderCard(reminder_id=changed.id)


def moved(reminder: Reminder, when: When, here: datetime) -> datetime | None:
    """ "To Monday" keeps its hour, and "to 6" keeps its day."""
    if when == When():
        return None
    old = reminder.at and reminder.at.astimezone(here.tzinfo)
    if old and not when.names_hours:
        when = replace(when, at=old.time().replace(second=0, microsecond=0))
    elif old and when.day == "any" and when.on is None and old > here:
        when = replace(when, on=old.date())
    return time_to_remind(when, here)


def _which(reminders: list[Reminder], said: str) -> Reminder | None:
    """The one whose words they used. If none fits best, they choose from the list."""
    words = known_words(said) - _NOT_THE_THING
    # Of one that repeats, the one to come stands for all of them.
    coming = {(r.what, r.repeats) for r in reminders if r.repeats and r.state == "pending"}
    reminders = [r for r in reminders if r.state == "pending" or (r.what, r.repeats) not in coming]
    fits = [(len(known_words(r.what) - _NOT_THE_THING & words), r) for r in reminders]
    best = max((count for count, _ in fits), default=0)
    found = [reminder for count, reminder in fits if count == best]
    return found[0] if best and len(found) == 1 else None


async def _change_length(
    ctx: VoiceContext, me: UUID, minutes: int, named: Person | None, before: Recall
) -> Card | None:
    """None when there is no such call, and then it is a new request."""
    if not SHORTEST <= minutes <= LONGEST:
        return None
    moment = await call_with(ctx, me, named, before)
    if moment is None:
        return None
    if moment.minutes == minutes:
        return MomentCard(moment_id=moment.id)
    draft = await agents.other_length(ctx, me, moment, minutes)
    return MoveCard(
        moment_id=moment.id,
        round=moment.round,
        start=moment.chosen_start,
        options=[start for start in draft.options if start > now()],
        windows=draft.windows,
        refused=draft.refused,
        minutes=minutes,
    )


async def _weekly_call(
    ctx: VoiceContext, me: UUID, named: Person | None, before: Recall
) -> Moment | None:
    """The one with whoever they name, or the only one there is."""
    found = []
    for one in await ctx.weekly.everyone():
        moment = await ctx.moments.get(one.moment_id)
        person = moment and me in (moment.asker_id, moment.other_id)
        person = person and await person_in(ctx, me, moment)
        if person and named in (None, person):
            found.append(moment)
    return found[0] if len(found) == 1 else None


async def call_with(
    ctx: VoiceContext, me: UUID, named: Person | None, before: Recall
) -> Moment | None:
    for call in before.calls:  # the one talked about last comes first
        moment = await ctx.moments.get(call.moment_id)
        person = moment and await person_in(ctx, me, moment)
        if person and named in (None, person):
            return moment
    return None
