"""The chat: the person says something, their agent answers with a card, and a yes sends it."""

import asyncio
import logging
from collections.abc import Awaitable
from dataclasses import dataclass, replace
from datetime import datetime, timedelta
from itertools import takewhile
from typing import Literal
from uuid import UUID, uuid5

from app.agent.errands import ERRANDS, asks_to_be_reminded, is_call, understand_all, when_free
from app.agent.everyday import begins_as_small_talk, small_talk, wants_a_new_one
from app.agent.follow_up import FollowUp, follow_up
from app.agent.hear_fact import HeardFact, hear_facts, looks_like_a_fact, wants_a_reminder
from app.agent.in_person import asks_to_change
from app.agent.language_asked import language_asked
from app.agent.names import in_order, names_in, one_named
from app.agent.plain_words import is_together, without_words
from app.agent.repeats import Repeats, next_time
from app.agent.replies import is_no, is_yes, says_cancel, says_they_talked
from app.agent.several import MOST_AT_ONCE, also_asked, for_each, who_gets_what
from app.agent.shifts import Shift, shift_said, shifted, shifted_reminder
from app.agent.times import When, span_of, time_to_remind, times_to_offer, windows_for
from app.agent.understand import SHORTEST, Request
from app.agent.wishes import MOST_WISHES, split_wishes
from app.features.calls import talks
from app.features.memories import service as memories
from app.features.memories.models import LONGEST_FACT, Fact
from app.features.memories.service import about_times, best_first
from app.features.moments import agents, weekly
from app.features.moments import service as moments
from app.features.moments.models import TRAVEL, Moment, expiry_of, now
from app.features.nearby.consent import is_still_linked
from app.features.reminders.mine import put_in_calendar
from app.features.reminders.mine import remove as remove_reminder
from app.features.reminders.store import Reminder
from app.features.thoughts import service as thoughts
from app.features.thoughts.models import Thought
from app.voice.budget import spending_for
from app.voice.context import Person, VoiceContext
from app.voice.errors import NotFound, Refused
from app.voice.files import mime_of
from app.voice.media import voice_extension
from app.voice.sarvam import DAILY_LIMIT, SpeechError

from . import suggest
from .inbox import tell
from .meetings import (
    USUAL_MINUTES,
    as_a_call,
    heard_without_ai,
    length_of,
    way_of,
    windows_of,
    with_place,
)
from .models import (
    CalendarCard,
    CallCard,
    CancelCard,
    Card,
    ChatMessage,
    DroppedCard,
    HelpCard,
    MemoriesCard,
    MemoryCard,
    MomentCard,
    MoveCard,
    NoTimesCard,
    PlanCard,
    ReminderCard,
    RemindersCard,
    SuggestionsCard,
    TalkedCard,
    ThoughtCard,
    WhoCard,
    WhyWho,
)
from .quick import call_with, moved, quick_answer
from .recall import MOST_CARDS, Recall, answer_id, person_in, recall

log = logging.getLogger("agara.chat")

# More than this is too much to read in a chat.
MOST_EVENTS = 20

# Sent with the times when they type "yes" and have not written a line of their own.
USUAL_LINE = {
    "hi-IN": "हम कब बात कर सकते हैं? जो समय ठीक लगे, चुन लीजिए।",
    "mr-IN": "आपण कधी बोलू शकतो? जी वेळ सोयीची असेल, ती निवडा.",
    "pa-IN": "ਅਸੀਂ ਕਦੋਂ ਗੱਲ ਕਰ ਸਕਦੇ ਹਾਂ? ਜੋ ਸਮਾਂ ਠੀਕ ਲੱਗੇ, ਚੁਣ ਲਓ।",
    "bn-IN": "আমরা কখন কথা বলতে পারি? যে সময়টা সুবিধা, বেছে নিন।",
    "en-IN": "When can we talk? Pick a time that suits you.",
}
USUAL_LINE_TO_MEET = {
    "hi-IN": "हम कब मिल सकते हैं? जो समय ठीक लगे, चुन लीजिए।",
    "mr-IN": "आपण कधी भेटू शकतो? जी वेळ सोयीची असेल, ती निवडा.",
    "pa-IN": "ਅਸੀਂ ਕਦੋਂ ਮਿਲ ਸਕਦੇ ਹਾਂ? ਜੋ ਸਮਾਂ ਠੀਕ ਲੱਗੇ, ਚੁਣ ਲਓ।",
    "bn-IN": "আমরা কখন দেখা করতে পারি? যে সময়টা সুবিধা, বেছে নিন।",
    "en-IN": "When can we meet? Pick a time that suits you.",
}


@dataclass(frozen=True)
class NewMessage:
    client_id: UUID
    words: str | None = None
    voice: bytes | None = None
    duration_ms: int | None = None


async def say(
    ctx: VoiceContext, owner_id: UUID, new: NewMessage
) -> tuple[ChatMessage, list[ChatMessage], Thought | None]:
    """Keep what the person said, and answer it: with one card, or one for each person they named.

    Safe to send again: all messages have IDs worked out from the phone's own, so a resend
    finds them, and one that was cut off halfway is finished.
    """
    message_id = uuid5(owner_id, str(new.client_id))
    mine = await ctx.chat.get(owner_id, message_id)
    if mine is None:
        mine = await _keep(ctx, owner_id, message_id, new)
    elif answers := await _answers_to(ctx, mine):
        return mine, answers, None
    thought = None
    before = await recall(ctx, owner_id, before=mine)
    with spending_for(owner_id):
        try:
            if mine.words is None:
                # First of all, as a "yes" can be spoken too.
                mine = await _listen(ctx, mine, await ctx.directory.people(owner_id))
        except SpeechError as error:
            cards = [await _without_ai(ctx, mine, error)]
        else:
            if card_and_thought := await _reply(ctx, mine, before):
                card, thought = card_and_thought
                cards = [card]
            else:
                earlier = await _open_request(ctx, mine, before)
                cards = await _answer(ctx, mine, earlier, before)
    answers = [
        ChatMessage(id=answer_id(mine, number), owner_id=owner_id, author="agent", card=card)
        for number, card in enumerate(cards)
    ]
    # The first one goes in last. Cut off before it, a resend starts over and adds what is missing.
    for answer in reversed(answers):
        await ctx.chat.add(answer)
    return mine, await _answers_to(ctx, mine), thought


async def _answers_to(ctx: VoiceContext, mine: ChatMessage) -> list[ChatMessage]:
    """What the agent answered to this message, or nothing if it has not finished."""
    ids = [answer_id(mine, number) for number in range(MOST_CARDS)]
    return _in_turn(mine, await ctx.chat.some(mine.owner_id, ids))


def _in_turn(mine: ChatMessage, messages: list[ChatMessage]) -> list[ChatMessage]:
    """The answers to this message among these, up to the first one that is missing."""
    by_id = {message.id: message for message in messages}
    answers = (by_id.get(answer_id(mine, number)) for number in range(MOST_CARDS))
    return list(takewhile(bool, answers))


async def _reply(
    ctx: VoiceContext, mine: ChatMessage, before: Recall
) -> tuple[Card, Thought | None] | None:
    """A typed yes or no to what the agent just proposed. It does the same as the button."""
    proposed = before.proposed
    # A typed yes never picks a place or sends one. The card is shown again, to tap.
    if before.shows_places and is_yes(mine.words):
        return before.shows_places, None
    if before.asks_talked and (talked := says_they_talked(mine.words)) is not None:
        return (await answer_talked(ctx, mine.owner_id, before.asks_talked, talked)).card, None
    # "Cancel it" is a no to a plan, and otherwise it is about a call.
    is_about_a_call = before.may_be_answered or says_cancel(mine.words)
    if is_no(mine.words) and (proposed or not is_about_a_call):
        return HelpCard(why="left_alone"), None
    if not is_yes(mine.words):
        return None
    if before.asks_me:
        return await _yes_to_them(ctx, before.asks_me), None
    if proposed is None:
        # "Ok" on its own is only polite. "Yes, send it" is not something to send to anyone.
        return None if small_talk(mine.words) else (HelpCard(why="nothing_open"), None)
    if before.are_several:
        return HelpCard(why="tap_each"), None
    words = None
    if isinstance(proposed.card, PlanCard):
        request = proposed.card.request
        if request.voice_id is None:
            language = (await ctx.directory.profile(mine.owner_id)).language
            lines = USUAL_LINE_TO_MEET if request.meeting else USUAL_LINE
            usual = lines.get(language, lines["en-IN"]) if proposed.card.options else None
            words = request.words_to_send or usual
            if words is None:
                return proposed.card, None
    try:
        done, thought = await say_yes(ctx, mine.owner_id, proposed.id, words)
    except Refused:
        return HelpCard(why="time_passed"), None
    return done.card, thought


async def get(ctx: VoiceContext, owner_id: UUID, message_id: UUID) -> ChatMessage:
    message = await ctx.chat.get(owner_id, message_id)
    if message is None:
        raise NotFound("We can't find that message.")
    return message


async def _keep(
    ctx: VoiceContext, owner_id: UUID, message_id: UUID, new: NewMessage
) -> ChatMessage:
    message = ChatMessage(id=message_id, owner_id=owner_id, author="me")
    if new.voice:
        length = thoughts.checked_length(new.duration_ms)
        path = f"{owner_id}/chat/{message_id}{voice_extension(new.voice)}"
        await ctx.files.put(path, new.voice)
        message = replace(message, voice_path=path, duration_ms=length)
    else:
        words = thoughts.tidy_words(new.words)
        if not words:
            raise Refused("Say or write something first.")
        message = replace(message, words=words)
    await ctx.chat.add(message)
    return message


async def _without_ai(ctx: VoiceContext, mine: ChatMessage, error: SpeechError) -> Card:
    """The app still works: they tap a name, and we offer the usual times."""
    if not await ctx.directory.people(mine.owner_id):
        return HelpCard(why=_why(error))
    voice_id = mine.id if mine.voice_path else None
    request = heard_without_ai(mine.words or "").model_copy(update={"voice_id": voice_id})
    return WhoCard(why=_why(error), request=request)


async def _open_request(ctx: VoiceContext, mine: ChatMessage, before: Recall) -> Request | None:
    """What the person last asked for, if nothing was sent yet. "No, Sunday" then makes sense."""
    said = [
        message
        for message in before.messages
        if message.author == "me" and message.created_at < mine.created_at
    ]
    # A "thanks" in between changes nothing.
    answers: list[ChatMessage] = []
    for message in reversed(said):
        answers = _in_turn(message, before.messages)
        card = answers[0].card if answers else None
        if not (isinstance(card, HelpCard) and card.why in ("hello", "thanks", "bye")):
            break
    kinds = WhoCard | PlanCard | NoTimesCard | ReminderCard | SuggestionsCard
    requests = [a.card.request for a in answers if isinstance(a.card, kinds) and a.card.request]
    if len(requests) > 1:
        # Only a name says which of them "Riya on Monday" is about.
        named = one_named(mine.words, await ctx.directory.people(mine.owner_id))
        requests = [r for r in requests if named and r.person_id == named.id]
    return requests[0] if len(requests) == 1 else None


async def _answer(
    ctx: VoiceContext, mine: ChatMessage, earlier: Request | None, before: Recall
) -> list[Card]:
    """The cards for everything they asked for in this message."""
    try:
        wishes = await split_wishes(ctx.reader, mine.words) if ctx.reader else [mine.words]
    except SpeechError:
        wishes = [mine.words]
    if len(wishes) == 1:
        return await _answer_one(ctx, mine, earlier, before)
    cards: list[Card] = []
    people = await ctx.directory.people(mine.owner_id)
    for number, words in enumerate(wishes[:MOST_WISHES]):
        # Each as if it were said alone, with an ID of its own for what it makes. A voice note was
        # spoken about all of it, so it goes along with none.
        part = replace(mine, id=uuid5(mine.id, f"wish {number}"), words=words, voice_path=None)
        cards += await _answer_one(ctx, part, earlier if number == 0 else None, before)
        # "Riya likes mornings, set up a call with her."
        before = replace(before, last_person=one_named(words, people) or before.last_person)
    return cards[:MOST_CARDS]


async def _answer_one(
    ctx: VoiceContext, mine: ChatMessage, earlier: Request | None, before: Recall
) -> list[Card]:
    """One card, or one for each person when they named several."""
    me = mine.owner_id
    here = now().astimezone((await ctx.directory.profile(me)).time_zone)
    people = await ctx.directory.people(me)
    # Asked at the same time, so that nobody waits longer. Without a second name it asks nothing.
    parts = asyncio.create_task(_parts(ctx, mine.words, people))
    request = await _understood(ctx, mine, earlier, before, here, parts)
    if not isinstance(request, Request):
        parts.cancel()
        return request
    try:
        requests = await _several(ctx, mine, request, await parts, people, here, earlier)
    except SpeechError:
        requests = [request]  # its card says who was left out
    if len(requests) == 1:
        [request] = requests
        return [await _call_in(ctx, mine, request, here) or await _card_for(ctx, me, request)]
    is_apart = request.intent == "find_moment" and is_together(mine.words)
    same = {"is_apart": is_apart, "voice_id": None}
    requests = [r.model_copy(update=same) for r in requests]
    return [await _card_for(ctx, me, r) for r in requests]


async def _yes_to_them(ctx: VoiceContext, moment: Moment) -> Card:
    """The other person asked for a time. With one on offer a yes is clear, and with more of them
    they tap the one they mean."""
    options = await moments.options_now(ctx, moment)
    if len(options) == 1:
        try:
            await moments.answer(ctx, moment, options[0])
        except Refused:
            pass  # taken a moment ago, and the card shows what is left
    return MomentCard(moment_id=moment.id)


async def _parts(
    ctx: VoiceContext, said: str, people: list[Person]
) -> list[tuple[Person, str]] | None:
    try:
        return await who_gets_what(ctx.reader, said, people) if ctx.reader else []
    except SpeechError:
        return None


async def _several(
    ctx: VoiceContext,
    mine: ChatMessage,
    request: Request,
    parts: list[tuple[Person, str]] | None,
    people: list[Person],
    here: datetime,
    earlier: Request | None,
) -> list[Request]:
    """One for each person they ask for."""
    place = request.meeting and request.meeting.words
    if place and len(in_order(without_words(mine.words, place), people)) < 2:
        # "Meet Riya at Nana's cafe" asks for nothing from Nana.
        parts = []
    if parts is None:
        others = await also_asked(ctx.reader, mine.words, request, people, here)
        if others:
            return [request.model_copy(update={"left_out": None}), *others]
        # Nobody could tell, so at least they hear who is not in this plan.
        rest = [p for p in in_order(mine.words, people) if p.id != request.person_id]
        return [request.model_copy(update={"left_out": rest[0].nickname if rest else None})]
    if len(parts) < 2:
        return [request.model_copy(update={"left_out": None})]
    found = await for_each(ctx.reader, mine.words, request, parts[:MOST_AT_ONCE], here)
    if earlier and earlier.person_id == request.person_id:
        # "And Riya too" leaves the open request for Dadi as it is.
        found = [request if r.person_id == request.person_id else r for r in found]
    return [r.model_copy(update={"left_out": None}) for r in found]


async def _call_in(
    ctx: VoiceContext, mine: ChatMessage, request: Request, here: datetime
) -> Card | None:
    """The call they already have with this person at the time they ask for. A second one is only
    for someone who says so."""
    if request.intent != "find_moment" or request.when == When() or wants_a_new_one(mine.words):
        return None
    windows = windows_for(request.when, SHORTEST, here)
    for moment in await ctx.moments.agreed(mine.owner_id):
        # A call that day is no answer to a wish to meet, nor the other way round.
        if moment.is_meeting != (request.meeting is not None):
            continue
        person = await person_in(ctx, mine.owner_id, moment)
        if person and person.id == request.person_id:
            if any(window.start <= moment.chosen_start < window.end for window in windows):
                if request.repeats == "weekly" and moment.asker_id == mine.owner_id:
                    # From next week on. Nothing goes out now, and one tap stops it.
                    await weekly.start(ctx, moment)
                return MomentCard(moment_id=moment.id)
    return None


async def _understood(
    ctx: VoiceContext,
    mine: ChatMessage,
    earlier: Request | None,
    before: Recall,
    here: datetime,
    parts: Awaitable[list[tuple[Person, str]] | None],
) -> list[Card] | Request:
    """The cards that answer this, or a request for someone that still needs one."""
    people = await ctx.directory.people(mine.owner_id)
    voice_id = mine.id if mine.voice_path else None
    facts: list[HeardFact] = []
    try:
        # A reminder that was just made can still be put right, and is no plan with anybody.
        is_open = earlier is not None and earlier.intent not in ERRANDS
        if card := await quick_answer(ctx, mine, here, people, before, is_open):
            return [card]
        if (shift := shift_said(mine.words, people)) and (
            card := await _shifted(ctx, mine, shift, earlier, before, here)
        ):
            return [card]
        if ctx.reader is None:
            raise SpeechError("no_key")
        # "Remind me to call Riya" is about no call that is planned, and tells nothing about her.
        is_plain = asks_to_be_reminded(mine.words)
        request, about, facts = await asyncio.gather(
            understand_all(
                ctx.reader, mine.words, people, here, earlier, voice_id, before.last_person
            ),
            _nothing(None)
            if is_plain
            else _about_a_call(ctx, mine.words, here, before, people, must_name=is_open),
            _nothing([])
            if is_plain
            else _facts(ctx, mine.words, here, people, before, must_look_like_it=True),
        )
        if about and len(await parts or []) > 1:
            # Asking for two people is something new, whatever the AI makes of one of them.
            about = None
        if about and about.what == "move" and request.meeting and not asks_to_change(mine.words):
            # "I want to meet Riya at Blue Tokai" is new, whatever call is agreed already.
            about = None
        if about is None and request.intent == "something_else":
            # In other languages the words alone don't show it, and this is the last guess left.
            is_named = request.name_said or names_in(mine.words, people)
            if is_named and not looks_like_a_fact(mine.words):
                facts = await _facts(ctx, mine.words, here, people, before)
    except SpeechError as error:
        return [await _without_ai(ctx, mine, error)]
    if facts and not wants_a_reminder(mine.words):
        return await _remember(ctx, mine, facts, earlier, here)
    match request.intent:
        case "remind":
            return [await _remind(ctx, mine, request, here, people)]
        case "see_reminders":
            return [RemindersCard()]
    # "What do I have on Sunday?" is about the whole day, and not only the call in it.
    asks_for_day = request.intent == "see_calendar" and about and about.what == "show"
    # "Tell Riya I'm late" has the words for her already.
    has_words = request.intent == "send_thought" and about and about.what == "late"
    if about and not has_words and (about.is_named or not asks_for_day):
        return [await _change_call(ctx, mine, about)]
    match request.intent:
        case "see_calendar":
            return [await _look_in_calendar(ctx, mine.owner_id, request, here)]
        case "something_else":
            return [HelpCard(why=begins_as_small_talk(mine.words) or "not_understood")]
    if not people:
        return [HelpCard(why="nobody_yet")]
    return request


async def _nothing[T](value: T) -> T:
    return value


async def _about_a_call(
    ctx: VoiceContext,
    said: str,
    here: datetime,
    before: Recall,
    people: list[Person],
    must_name: bool,
) -> FollowUp | None:
    if not before.calls:
        return None
    try:
        names = [person.nickname for person in people]
        return await follow_up(
            ctx.reader, said, here, before.calls, names, before.conversation, must_name
        )
    except SpeechError:
        # The other reading of the same words may still make sense.
        return None


async def _facts(
    ctx: VoiceContext,
    said: str,
    here: datetime,
    people: list[Person],
    before: Recall,
    must_look_like_it: bool = False,
) -> list[HeardFact]:
    if ctx.memories is None or not people or (must_look_like_it and not looks_like_a_fact(said)):
        return []
    try:
        return await hear_facts(ctx.reader, said, people, here, before.last_person)
    except SpeechError:
        # The other reading of the same words may still make sense.
        return []


async def _remember(
    ctx: VoiceContext,
    mine: ChatMessage,
    facts: list[HeardFact],
    earlier: Request | None,
    here: datetime,
) -> list[Card]:
    heard = facts[0]
    if heard.person is None and (heard.names_someone or heard.what == "remember"):
        return [HelpCard(why="about_whom")]
    if heard.what != "remember":
        person_id = heard.person and heard.person.id
        return [MemoriesCard(person_id=person_id, to_forget=heard.what == "forget")]
    is_changed = False
    # The IDs come from the message, so a resend does not add them twice.
    for number, heard in enumerate(found for found in facts if found.person):
        fact = Fact(
            id=uuid5(mine.id, f"memory {number}"),
            owner_id=mine.owner_id,
            person_id=heard.person.id,
            kind=heard.about,
            words=heard.words[:LONGEST_FACT],
            when=heard.when,
        )
        is_changed |= await memories.keep(ctx, fact)
        await memories.remind_of_birthday(ctx, fact, here)
    kept: Card = MemoryCard(memory_id=fact.id, person_id=fact.person_id, is_changed=is_changed)
    if len(facts) > 1:
        is_one = len({heard.person for heard in facts}) == 1
        kept = MemoriesCard(person_id=fact.person_id if is_one else None)
    if (
        any(heard.about != "note" for heard in facts)
        and earlier
        and earlier.intent == "find_moment"
        and earlier.person_id == fact.person_id
        and not earlier.when.names_hours
    ):
        # Said about a plan that still waits for a yes, so that plan gets better times.
        return [kept, await _card_for(ctx, mine.owner_id, earlier)]
    return [kept]


async def _change_call(ctx: VoiceContext, mine: ChatMessage, about: FollowUp) -> Card:
    me = mine.owner_id
    moment = about.moment_id and await ctx.moments.get(about.moment_id)
    if not moment:
        return HelpCard(why="no_call")
    if about.what == "show":
        return MomentCard(moment_id=moment.id)
    if about.what == "cancel":
        return CancelCard(moment_id=moment.id)
    if about.what == "late":
        # The call stays as it is. The other person hears of it, in their words.
        person = await person_in(ctx, me, moment)
        request = Request(
            intent="send_thought",
            person_id=person and person.id,
            words_to_send=mine.words,
            language=language_asked(mine.words, None)[0],
            voice_id=mine.id if mine.voice_path else None,
        )
        return await _card_for(ctx, me, request)
    wanted = about.wanted
    if about.same_time and moment.chosen_start and wanted != When() and not wanted.names_hours:
        here = moment.chosen_start.astimezone((await ctx.directory.profile(me)).time_zone)
        wanted = replace(wanted, at=here.time())
    draft = await agents.other_times(ctx, me, moment, wanted, about.busy)
    return await _offer(ctx, me, moment, draft)


async def _shifted(
    ctx: VoiceContext,
    mine: ChatMessage,
    shift: Shift,
    earlier: Request | None,
    before: Recall,
    here: datetime,
) -> Card | None:
    """ "An hour later", for the plan that is open or else the call talked about last."""
    me = mine.owner_id
    if earlier and earlier.reminder_id:
        kept = await ctx.reminders.get(me, earlier.reminder_id)
        if kept and kept.at and kept.state == "pending":
            at = shifted_reminder(shift, kept.at.astimezone(here.tzinfo))
            if at <= here:
                return HelpCard(why="time_passed")
            await ctx.reminders.save(replace(kept, at=at))
            return ReminderCard(reminder_id=kept.id, request=earlier)
    plan = before.proposed.card if before.proposed else None
    if earlier and isinstance(plan, PlanCard) and plan.options:
        options = [start.astimezone(here.tzinfo) for start in plan.options]
        for when in shifted(shift, options, length_of(earlier)):
            card = await _card_for(ctx, me, earlier.model_copy(update={"when": when}))
            if not isinstance(card, NoTimesCard):
                break
        return card
    named = one_named(mine.words, await ctx.directory.people(me))
    moment = await call_with(ctx, me, named, before)
    starts = [moment.chosen_start] if moment and moment.chosen_start else moment and moment.options
    if not starts:
        return None
    for when in shifted(shift, [start.astimezone(here.tzinfo) for start in starts], moment.minutes):
        draft = await agents.other_times(ctx, me, moment, when, When())
        if draft.options:
            break
    if not draft.options:
        # The times on offer stay, and they hear that there is nothing else on that side of them.
        return _move_card(moment, draft)
    return await _offer(ctx, me, moment, draft)


async def _offer(ctx: VoiceContext, me: UUID, moment: Moment, draft: Moment) -> Card:
    if me == moment.other_id and moment.state == "asking":
        # They were asked and can't make it, so there is nothing to give up. New times come at once.
        await agents.move(ctx, moment, draft, me)
        return MomentCard(moment_id=moment.id)
    return _move_card(moment, draft)


def is_still_agreed(moment: Moment, card: DroppedCard) -> bool:
    return moment.state == "agreed" and moment.round == card.round


async def settle_dropped(
    ctx: VoiceContext, me: UUID, message_id: UUID, choice: Literal["move", "cancel", "keep"]
) -> ChatMessage:
    """What to do about a call they deleted in Google Calendar."""
    message = await get(ctx, me, message_id)
    if not isinstance(message.card, DroppedCard):
        return message  # a second tap
    moment = await moments.get(ctx, me, message.card.moment_id)
    done: Card = MomentCard(moment_id=moment.id)
    if is_still_agreed(moment, message.card):
        if choice == "cancel":
            await moments.withdraw(ctx, moment, me)
        elif choice == "keep":
            await moments.put_back(ctx, me, moment)
        else:
            # They see the times first, and the call stands until they say yes to them.
            done = _move_card(moment, await agents.other_times(ctx, me, moment, When(), When()))
    await ctx.chat.set_card(me, message_id, done)
    return replace(message, card=done)


async def answer_talked(ctx: VoiceContext, me: UUID, message_id: UUID, talked: bool) -> ChatMessage:
    """ "Did you two talk?" The first answer counts."""
    message = await get(ctx, me, message_id)
    if not isinstance(message.card, TalkedCard) or message.card.answer is not None:
        return message
    done = message.card.model_copy(update={"answer": "yes" if talked else "no"})
    await ctx.chat.set_card(me, message_id, done)
    if talked:
        await talks.store().record(me, done.person_id, now())
    return replace(message, card=done)


def _move_card(moment: Moment, draft: Moment) -> MoveCard:
    return MoveCard(
        moment_id=moment.id,
        round=moment.round,
        start=moment.chosen_start,
        options=draft.options,
        windows=draft.windows,
        refused=draft.refused,
    )


async def _remind(
    ctx: VoiceContext, mine: ChatMessage, request: Request, here: datetime, people: list[Person]
) -> Card:
    kept = request.reminder_id and await ctx.reminders.get(mine.owner_id, request.reminder_id)
    if kept and kept.state != "pending":
        # It has rung or was removed since, so this is a new one.
        kept, request = None, request.model_copy(update={"reminder_id": None})
    if request.in_minutes:
        at = here + timedelta(minutes=request.in_minutes)
    elif kept and kept.at:
        # "Not tomorrow, Monday" about the one just made keeps its hour.
        at = moved(kept, request.when, here) or kept.at
        request = request.model_copy(update={"repeats": request.repeats or kept.repeats})
    else:
        at = time_to_remind(request.when, here)
    if at and request.repeats and (at <= here or _is_day_off(at, request.repeats)):
        at = next_time(at, request.repeats, here.tzinfo, after=here)
    if at and at <= here:
        return HelpCard(why="time_passed")
    # The ID comes from the message, so a resend does not add it twice.
    reminder_id = request.reminder_id or uuid5(mine.id, "reminder")
    next_free = at is None and when_free(mine.words)
    call = next_free and is_call(request.remind_of)
    person = one_named(request.remind_of, people) if call else None
    await ctx.reminders.save(
        Reminder(
            id=reminder_id,
            owner_id=mine.owner_id,
            what=request.remind_of,
            next_free=next_free,
            person_id=person.id if person else None,
            at=at,
            repeats=request.repeats if at else None,
        )
    )
    still_open = request.model_copy(update={"reminder_id": reminder_id})
    return ReminderCard(
        reminder_id=reminder_id,
        request=still_open,
        is_only_once=request.is_only_once,
    )


def _is_day_off(at: datetime, repeats: Repeats) -> bool:
    return repeats == "weekdays" and at.weekday() >= 5


async def _look_in_calendar(
    ctx: VoiceContext, owner_id: UUID, request: Request, here: datetime
) -> Card:
    span = span_of(request.when, here)
    try:
        events = await ctx.calendars.events(owner_id, span)
    except Exception as error:  # noqa: BLE001
        log.error("calendar read failed: %s", type(error).__name__)
        return CalendarCard(state="unavailable", start=span.start, end=span.end)
    state = "not_connected" if events is None else "found"
    shown = (events or [])[:MOST_EVENTS]
    return CalendarCard(state=state, start=span.start, end=span.end, events=shown)


async def _listen(ctx: VoiceContext, mine: ChatMessage, people: list[Person]) -> ChatMessage:
    if ctx.speech is None:
        raise SpeechError("no_key")
    audio = await ctx.files.get(mine.voice_path)
    names = [person.nickname for person in people]
    heard = await ctx.speech.transcribe(audio, mime_of(mine.voice_path), names)
    await ctx.chat.set_words(mine.owner_id, mine.id, heard.text)
    return replace(mine, words=heard.text)


def _why(error: SpeechError) -> WhyWho:
    return {DAILY_LIMIT: "daily_limit", "nothing_heard": "not_heard"}.get(error.reason, "no_answer")


# What the reminder says, in the owner's language.
_CALL_WORDS = {
    "hi-IN": "{name} को फ़ोन करें",
    "mr-IN": "{name} यांना फोन करा",
    "pa-IN": "{name} ਨੂੰ ਫ਼ੋਨ ਕਰੋ",
    "bn-IN": "{name}-কে ফোন করুন",
}


async def _remind_to_call(
    ctx: VoiceContext, owner_id: UUID, person: Person, at: datetime
) -> Reminder:
    """For someone who can only be rung. One at a time for each person: a new good time takes
    the place of the one before."""
    language = (await ctx.directory.profile(owner_id)).language
    what = _CALL_WORDS.get(language, "Call {name}").format(name=person.nickname)
    reminder = Reminder(
        id=uuid5(owner_id, f"call {person.id} at {at.isoformat()}"),
        owner_id=owner_id,
        what=what,
        at=at,
        person_id=person.id,
    )
    for earlier in await ctx.reminders.open(owner_id):
        is_older = earlier.state == "pending" and earlier.id != reminder.id
        if earlier.person_id == person.id and is_older:
            await remove_reminder(ctx, owner_id, earlier.id)
    await ctx.reminders.save(reminder)
    # They removed this very one before, and ask for it again.
    await ctx.reminders.put_back(owner_id, reminder.id, at)
    return reminder


async def _own_time(
    ctx: VoiceContext, owner_id: UUID, person: Person, request: Request
) -> datetime | None:
    """The time they named, when all that is in the way is the call they already planned with this
    same person."""
    if not request.when.at:
        return None
    zone = (await ctx.directory.profile(owner_id)).time_zone
    for window in windows_for(request.when, USUAL_MINUTES, now().astimezone(zone)):
        for planned in await ctx.reminders.open(owner_id):
            is_theirs = planned.person_id == person.id and planned.state == "pending"
            if not is_theirs or not planned.at:
                continue
            if abs(planned.at - window.start) < timedelta(minutes=USUAL_MINUTES):
                return window.start
    return None


async def _card_for(ctx: VoiceContext, owner_id: UUID, request: Request) -> Card:
    person = request.person_id and await ctx.directory.person(owner_id, request.person_id)
    if not person:
        why = "not_in_circle" if request.name_said else "nobody_named"
        return WhoCard(why=why, request=request)
    if (request.left_out or "").casefold() == person.nickname.casefold():
        # They tapped the second name themselves.
        request = request.model_copy(update={"left_out": None})
    call = CallCard(person_id=person.id, left_out=request.left_out, meeting=request.meeting)
    if request.intent == "start_now":
        return call
    can_be_sent_to = person.user_id is not None or person.has_whatsapp
    if request.intent == "send_thought":
        return PlanCard(request=request) if can_be_sent_to else call

    if request.meeting and not can_be_sent_to:
        # They ring now to agree on it, so there is no time to work out or to remind them of.
        return call
    options, memory_ids = await _times(ctx, owner_id, person, request)
    if not can_be_sent_to:
        best = options[0] if options else await _own_time(ctx, owner_id, person, request)
        if best is None:
            return call
        reminder = await _remind_to_call(ctx, owner_id, person, best)
        # A time they named is a plan. One that we suggest is only a suggestion.
        in_calendar = bool(request.when.at) and await put_in_calendar(ctx, reminder)
        kept = {"best_time": best, "reminder_id": reminder.id, "in_calendar": in_calendar}
        return call.model_copy(update=kept)
    if not options:
        return NoTimesCard(request=request)
    way = way_of(request, person)
    return PlanCard(request=request, options=options, way=way, memory_ids=memory_ids)


async def _times(
    ctx: VoiceContext, owner_id: UUID, person: Person, request: Request
) -> tuple[list[datetime], list[UUID]]:
    """Times that suit the asker, and what they once said about this person that the times fit. The
    other person, or their agent, then chooses."""
    profile = await ctx.directory.profile(owner_id)
    zone = profile.time_zone
    minutes = length_of(request)
    wished = windows_of(request, now().astimezone(zone))
    # A clock time they named themselves matters more than their usual quiet hours.
    free = await moments.free_for(
        ctx,
        owner_id,
        wished,
        keeps_quiet=not request.when.at,
        travel=TRAVEL if request.meeting else timedelta(),
    )
    # Hours they name now matter more than a habit.
    known = [] if request.when.names_hours else await about_times(ctx, owner_id, person.id)
    for windows, memory_ids in best_first(free, known, person.time_zone):
        if options := times_to_offer(
            windows, minutes, [zone, person.time_zone], is_meeting=bool(request.meeting)
        ):
            return options, memory_ids
    return [], []


async def choose_person(
    ctx: VoiceContext, owner_id: UUID, message_id: UUID, person_id: UUID
) -> ChatMessage:
    """They tapped a name under "Who do you mean?". The rest of the request stands."""
    message = await get(ctx, owner_id, message_id)
    if not isinstance(message.card, WhoCard):
        return message
    if await ctx.directory.person(owner_id, person_id) is None:
        raise NotFound("That person isn't in your circle.")
    request = message.card.request.model_copy(update={"person_id": person_id})
    card = await _card_for(ctx, owner_id, request)
    await ctx.chat.set_card(owner_id, message_id, card)
    return replace(message, card=card)


async def say_yes(
    ctx: VoiceContext,
    owner_id: UUID,
    message_id: UUID,
    words: str | None,
    place: str | None = None,
    as_call: bool = False,
) -> tuple[ChatMessage, Thought | None]:
    """The person agreed to the plan, so it goes out now, and only now.

    Without `words`, their voice note goes. Returns a new thought that still needs its words.
    """
    message = await get(ctx, owner_id, message_id)
    card = message.card
    if isinstance(card, SuggestionsCard):
        # "Or just call", while nothing is sent. Otherwise it is a late tap on the old plan.
        if not (as_call and card.request and await suggest.drop(ctx, owner_id, card.set_id)):
            return message, None
        done = await _card_for(ctx, owner_id, as_a_call(card.request))
        await ctx.chat.set_card(owner_id, message_id, done)
        return replace(message, card=done), None
    if isinstance(card, MomentCard | ThoughtCard):
        return message, None  # a second tap
    if isinstance(card, MoveCard | CancelCard):
        done = await _do_change(ctx, owner_id, card)
        await ctx.chat.set_card(owner_id, message_id, done)
        return replace(message, card=done), None
    if not isinstance(card, PlanCard):
        raise Refused("There is nothing to send yet.")
    if as_call:
        # Before the times are looked at, as this asks for new ones. Nothing is sent.
        done = await _card_for(ctx, owner_id, as_a_call(card.request))
        await ctx.chat.set_card(owner_id, message_id, done)
        return replace(message, card=done), None
    person = await ctx.directory.person(owner_id, card.request.person_id)
    if person is None:
        raise NotFound("That person isn't in your circle.")
    card = card.model_copy(update={"request": with_place(card.request, place, person)})
    options = [start for start in card.options if start > now()]
    if card.options and not options:
        raise Refused("Those times have passed. Please ask for new ones.")

    thought, is_new = await _make_thought(ctx, owner_id, message_id, card.request, words)
    done: Card
    if options:
        moment = await _make_moment(ctx, owner_id, message_id, card, person, options, thought)
        done = MomentCard(moment_id=moment.id)
    else:
        done = ThoughtCard(thought_id=thought.id, owner_id=owner_id)
        if person.user_id:
            await tell(ctx, person.user_id, done, thought.id, "sent")
    if person.user_id:
        # By WhatsApp, it counts as sent once its link is made.
        await thoughts.mark_sent(ctx, thought)
    await ctx.chat.set_card(owner_id, message_id, done)
    return replace(message, card=done), thought if is_new else None


async def _do_change(ctx: VoiceContext, me: UUID, card: MoveCard | CancelCard) -> MomentCard:
    moment = await moments.get(ctx, me, card.moment_id)
    if isinstance(card, CancelCard):
        await moments.withdraw(ctx, moment, me)
    elif (moment.round, moment.chosen_start) == (card.round, card.start):
        options = [start for start in card.options if start > now()]
        if not options:
            raise Refused("Those times have passed. Please ask for new ones.")
        if moment.other_id and not await is_still_linked(
            ctx.directory, moment.asker_id, moment.person_id, moment.other_id
        ):
            raise Refused("You two are not linked any more.")
        draft = replace(
            moment,
            options=options,
            windows=card.windows,
            refused=card.refused,
            minutes=card.minutes or moment.minutes,
        )
        await agents.move(ctx, moment, draft, me)
    # Otherwise it was settled or moved since, and they see how it stands now.
    return MomentCard(moment_id=moment.id)


async def _make_thought(
    ctx: VoiceContext, owner_id: UUID, message_id: UUID, request: Request, words: str | None
) -> tuple[Thought, bool]:
    new = thoughts.NewThought(
        person_id=request.person_id,
        kind="text",
        client_id=message_id,
        words=words,
        language=request.language,
    )
    if words is None:
        note = request.voice_id and await ctx.chat.get(owner_id, request.voice_id)
        if not note:
            raise Refused("Write a line first.")
        new = replace(
            new,
            kind="voice",
            # "Tell Riya in Punjabi that" is for the agent, and is not carried across.
            words=(request.language and request.words_to_send) or note.words,
            file=await ctx.files.get(note.voice_path),
            duration_ms=note.duration_ms,
        )
    return await thoughts.create(ctx, owner_id, new)


async def _make_moment(
    ctx: VoiceContext,
    owner_id: UUID,
    message_id: UUID,
    card: PlanCard,
    person: Person,
    options: list[datetime],
    thought: Thought,
) -> Moment:
    minutes = length_of(card.request)
    zone = (await ctx.directory.profile(owner_id)).time_zone
    moment = Moment(
        id=uuid5(message_id, "moment"),
        asker_id=owner_id,
        person_id=person.id,
        other_id=person.user_id,
        minutes=minutes,
        way=card.way,
        place=card.request.meeting,
        # All the time they said would do, so that the other person's agent can suggest more.
        windows=windows_of(card.request, now().astimezone(zone)),
        options=options,
        expires_at=expiry_of(options),
        thought_id=thought.id,
    )
    await moments.ask(ctx, moment)
    if card.request.repeats == "weekly" and not moment.is_meeting:
        await weekly.start(ctx, moment)
    return moment
