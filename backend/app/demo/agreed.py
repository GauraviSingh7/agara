"""What the agents have already done when a visit starts. The times are not written down here: the
two agents find them in both calendars, as they would for anyone.
"""

from dataclasses import replace
from datetime import time, timedelta
from uuid import UUID, uuid4

from app.agent.times import When, windows_for
from app.features.chat.models import ChatMessage, MomentCard
from app.features.moments import agents
from app.features.moments import service as moments
from app.features.moments.models import Moment, Place, expiry_of, now
from app.features.thoughts.models import Thought
from app.voice.context import INDIA, VoiceContext

COFFEE = Place(kind="named", words="Khan Market")
COFFEE_MINUTES, CALL_MINUTES = 90, 20
DAYTIME = {"after": time(10), "before": time(19)}


async def meet_kabir(ctx: VoiceContext, me: UUID, person_id: UUID, kabir: UUID) -> None:
    """A coffee that both have said yes to, at the weekend if that suits them."""
    here = now().astimezone(INDIA)
    await _say(ctx, me, "Kabir se weekend pe coffee pe milna hai, Khan Market mein")
    draft = Moment(
        asker_id=me,
        person_id=person_id,
        other_id=kabir,
        minutes=COFFEE_MINUTES,
        way="in_person",
        place=COFFEE,
        windows=[],
        options=[],
        expires_at=expiry_of([here]),
    )
    hours = [
        windows_for(When(day=day, **DAYTIME), COFFEE_MINUTES, here)
        for day in ("saturday", "sunday", "any")
    ]
    await agents.book_now(ctx, draft, hours)


async def ask_meera(ctx: VoiceContext, me: UUID, person_id: UUID, meera: UUID) -> None:
    """A question that waits for Meera's own yes, so that the visitor can be Meera and give it."""
    here = now().astimezone(INDIA)
    note = Thought(
        id=uuid4(),
        owner_id=me,
        person_id=person_id,
        kind="text",
        words="How is the running going? Let's catch up.",
        words_language="en-IN",
        translation="दौड़ने की तैयारी कैसी चल रही है? चलो, बात करते हैं।",
        listener_language="hi-IN",
        words_state="ready",
        sent_at=now(),
    )
    windows = windows_for(When(), CALL_MINUTES, here + timedelta(days=1))
    draft = Moment(
        asker_id=me,
        person_id=person_id,
        other_id=meera,
        minutes=CALL_MINUTES,
        way="meet",
        thought_id=note.id,
        windows=windows,
        options=[],
        expires_at=expiry_of([here]),
    )
    draft = await agents.other_times(ctx, me, draft, When(), When())
    if not draft.options:
        return
    await ctx.thoughts.add(note)
    await _say(ctx, me, "Ask Meera when she can talk this week")
    await moments.ask(ctx, replace(draft, expires_at=expiry_of(draft.options)))
    card = MomentCard(moment_id=draft.id)
    await ctx.chat.add(ChatMessage(owner_id=me, author="agent", card=card))


async def _say(ctx: VoiceContext, me: UUID, words: str) -> None:
    await ctx.chat.add(ChatMessage(owner_id=me, author="me", words=words))
