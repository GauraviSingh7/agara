"""What the home screen shows around the chat. Everything belongs to other features."""

from uuid import UUID

from app.features.chat.recall import person_in
from app.voice.context import VoiceContext

from .models import CallOut, HomeOut, PersonOut, ReminderOut


async def home(ctx: VoiceContext, me: UUID) -> HomeOut:
    calls = {}
    for moment in sorted(await ctx.moments.agreed(me), key=lambda m: m.chosen_start):
        # Someone who left the circle is not named here either.
        if person := await person_in(ctx, me, moment):
            calls.setdefault(person.id, (person, moment))
    # A dict keeps its order, so the first one is the soonest.
    person, soonest = next(iter(calls.values()), (None, None))
    return HomeOut(
        people=[
            PersonOut(
                id=p.id,
                nickname=p.nickname,
                next_call=calls[p.id][1].chosen_start if p.id in calls else None,
            )
            for p in await ctx.directory.people(me)
        ],
        next_call=soonest
        and CallOut(
            moment_id=soonest.id,
            nickname=person.nickname,
            start=soonest.chosen_start,
            minutes=soonest.minutes,
            way=soonest.way,
            is_mine=soonest.asker_id == me,
            join_url=soonest.join_url,
        ),
        reminders=[
            ReminderOut(id=r.id, what=r.what, at=r.at) for r in await ctx.reminders.open(me)
        ],
    )
