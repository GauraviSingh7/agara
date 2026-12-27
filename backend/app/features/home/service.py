"""What the home screen shows around the chat. Everything belongs to other features."""

from uuid import UUID

from app.features.chat.recall import person_in
from app.features.moments.models import Moment
from app.features.moments.place_out import place_out
from app.features.nearby.consent import has_linked_back
from app.voice.context import Person, VoiceContext

from .models import CallOut, HomeOut, PersonOut, ReminderOut


async def home(ctx: VoiceContext, me: UUID) -> HomeOut:
    calls = {}
    ahead = [moment for moment in await ctx.moments.agreed(me) if moment.is_ahead]
    for moment in sorted(ahead, key=lambda m: m.chosen_start):
        # Someone who left the circle is not named here either.
        if person := await person_in(ctx, me, moment):
            calls.setdefault(person.id, (person, moment))
    # A dict keeps its order, so the first one is the soonest.
    person, soonest = next(iter(calls.values()), (None, None))
    people = await ctx.directory.people(me)
    return HomeOut(
        people=[
            _person(p, await _has_app(ctx, me, p), calls[p.id][1] if p.id in calls else None, me)
            for p in people
        ],
        next_call=soonest
        and CallOut(
            moment_id=soonest.id,
            nickname=person.nickname,
            start=soonest.chosen_start,
            minutes=soonest.minutes,
            way=soonest.way,
            place=place_out(soonest.way, soonest.place, soonest.asker_id == me),
            is_mine=soonest.asker_id == me,
            join_url=soonest.join_url,
        ),
        reminders=[
            ReminderOut(
                id=r.id, what=r.what, at=r.at, next_free=r.next_free and r.state == "pending"
            )
            for r in await ctx.reminders.open(me)
        ],
    )


async def _has_app(ctx: VoiceContext, me: UUID, person: Person) -> bool:
    return bool(person.user_id) and await has_linked_back(ctx.directory, me, person.user_id)


def _person(person: Person, has_app: bool, next_one: Moment | None, me: UUID) -> PersonOut:
    return PersonOut(
        id=person.id,
        nickname=person.nickname,
        has_app=has_app,
        next_call=next_one and next_one.chosen_start,
        way=next_one and next_one.way,
        place=next_one and place_out(next_one.way, next_one.place, next_one.asker_id == me),
    )
