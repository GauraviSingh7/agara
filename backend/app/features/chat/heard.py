"""Someone with no app says when they can talk, and the agent turns it into times to offer."""

from app.agent.hear_time import Heard, hear_time
from app.agent.times import When, span_of, times_to_offer, windows_for
from app.agent.understand import Request
from app.features.moments import agents
from app.features.moments import service as moments
from app.features.moments.models import Moment, now
from app.features.thoughts.models import Thought
from app.voice.budget import spending_for
from app.voice.context import Person, VoiceContext
from app.voice.sarvam import SpeechError, nobody_waiting

from .inbox import tell
from .meetings import USUAL_MINUTES
from .models import MoveCard, PlanCard

# On the same letter new times can be offered, also after "none of these".
_CAN_MOVE = ("asking", "suggesting", "agreed", "closed")


async def offer_heard_time(ctx: VoiceContext, reply: Thought) -> None:
    """Runs once the words of a guest's answer are written. The answer itself is shown first."""
    person = await ctx.directory.person(reply.owner_id, reply.person_id)
    if ctx.reader is None or not reply.words or person is None:
        return
    here = now().astimezone(person.time_zone)
    try:
        with spending_for(reply.owner_id), nobody_waiting():
            heard = await hear_time(ctx.reader, reply.words, here)
    except SpeechError:
        # The answer is in the chat, and says the same.
        return
    if heard is None:
        return
    moment = await ctx.moments.for_thought(reply.reply_to)
    if moment and moment.state in _CAN_MOVE:
        card = await _other_times(ctx, moment, heard, here)
    else:
        card = await _new_request(ctx, reply, person, heard, here)
    if card:
        await tell(ctx, reply.owner_id, card, reply.id, "time")


async def _other_times(ctx: VoiceContext, moment: Moment, heard: Heard, here) -> MoveCard | None:
    if moment.state == "agreed" and _suits(moment, heard, here):
        # "See you on Sunday then", about the call on Sunday.
        return None
    draft = await agents.other_times(
        ctx, moment.asker_id, moment, heard.wanted, heard.busy, here=here
    )
    if not draft.options:
        return None
    return MoveCard(
        moment_id=moment.id,
        round=moment.round,
        start=moment.chosen_start,
        options=draft.options,
        windows=draft.windows,
        refused=draft.refused,
        from_answer=True,
    )


def _suits(moment: Moment, heard: Heard, here) -> bool:
    slot = moment.slot(moment.chosen_start)
    if heard.busy != When():
        busy = span_of(heard.busy, here)
        return slot.end <= busy.start or busy.end <= slot.start
    wanted = windows_for(heard.wanted, moment.minutes, here)
    return any(window.start <= slot.start and slot.end <= window.end for window in wanted)


async def _new_request(
    ctx: VoiceContext, reply: Thought, person: Person, heard: Heard, here
) -> PlanCard | None:
    """There was no question about a time in the letter, and they named one themselves."""
    if heard.wanted == When():
        return None
    windows = windows_for(heard.wanted, USUAL_MINUTES, here)
    free = await moments.free_for(ctx, reply.owner_id, windows)
    zone = (await ctx.directory.profile(reply.owner_id)).time_zone
    options = times_to_offer(free, USUAL_MINUTES, [zone, person.time_zone])
    if not options:
        return None
    request = Request(person_id=person.id, when=heard.wanted)
    return PlanCard(request=request, options=options, way="phone", from_answer=True)
