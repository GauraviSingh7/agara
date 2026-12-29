"""The bell. A line is kept when something happens, and shown only while it is still true for the
one who reads it: an item on someone's board stops being told once it is gone, kept private, or
the two are no longer linked.
"""

import logging
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.features.board.store import Item
from app.features.moments.models import Moment
from app.voice.context import VoiceContext

from .store import Alert, Kind

log = logging.getLogger(__name__)


class AlertOut(BaseModel):
    id: UUID
    kind: Kind
    # As the reader knows them.
    nickname: str
    person_id: UUID
    title: str | None
    # Where the bell opens the chat. None for those that open somewhere else.
    message_id: UUID | None
    created_at: datetime
    is_read: bool


class AlertsOut(BaseModel):
    unread: int
    items: list[AlertOut]


async def linked(ctx: VoiceContext, owner_id: UUID, person_id: UUID, invite_id: UUID) -> None:
    """Someone answered the owner's invite, and that linked them."""
    await _keep(ctx, Alert(owner_id, "linked", person_id, invite_id))


async def put_up(ctx: VoiceContext, item: Item) -> None:
    """Everyone linked with its owner hears of it, unless it is kept private."""
    if item.is_private:
        return
    for person in await ctx.directory.people(item.owner_id):
        if person.user_id in (None, item.owner_id):
            continue
        if owner := await _as_known(ctx, person.user_id, item.owner_id):
            await _keep(ctx, Alert(person.user_id, "board", owner, item.id, item.title))


async def alerts(ctx: VoiceContext, me: UUID) -> AlertsOut:
    people = {person.id: person for person in await ctx.directory.people(me)}
    accounts = [p.user_id for p in people.values() if p.user_id not in (None, me)]
    seen = {item.id for item in await ctx.board.open_of(accounts)} if accounts else set()
    items = []
    for alert in await ctx.alerts.latest(me):
        person = people.get(alert.person_id)
        if person is None:
            continue
        if alert.kind == "board" and (person.user_id is None or alert.about_id not in seen):
            continue
        items.append(
            AlertOut(
                id=alert.id,
                kind=alert.kind,
                nickname=person.nickname,
                person_id=person.id,
                title=alert.title,
                message_id=alert.message_id,
                created_at=alert.created_at,
                is_read=alert.read_at is not None,
            )
        )
    return AlertsOut(unread=sum(not item.is_read for item in items), items=items)


async def read_all(ctx: VoiceContext, me: UUID) -> None:
    await ctx.alerts.read_all(me)


async def news(
    ctx: VoiceContext,
    me: UUID,
    person_id: UUID,
    kind: Kind,
    event: UUID,
    message_id: UUID | None = None,
) -> None:
    await _keep(ctx, Alert(me, kind, person_id, event, message_id=message_id))


async def call_changed(
    ctx: VoiceContext, moment: Moment, actor: UUID, kind: Kind, event: UUID, told: str
) -> None:
    """`told` is the event of the card that the chat was given for it, which the bell opens."""
    # Here, as the chat tells the bell too.
    from app.features.chat.inbox import message_of

    if moment.other_id is None:
        return
    if actor == moment.other_id:
        card = message_of(moment.id, told, moment.asker_id)
        await news(ctx, moment.asker_id, moment.person_id, kind, event, card)
    else:
        try:
            person = await _as_known(ctx, moment.other_id, actor)
        except Exception as error:
            log.error("looking up a call alert failed: %s", type(error).__name__)
            return
        if person:
            card = message_of(moment.id, told, moment.other_id)
            await news(ctx, moment.other_id, person, kind, event, card)


async def _keep(ctx: VoiceContext, alert: Alert) -> None:
    """The bell is extra: what happened stands even if it can't be told."""
    try:
        await ctx.alerts.add(alert)
    except Exception as error:  # noqa: BLE001
        log.error("keeping a %s alert failed: %s", alert.kind, type(error).__name__)


async def _as_known(ctx: VoiceContext, me: UUID, other: UUID) -> UUID | None:
    """The other's row in my circle, if I have them linked back."""
    return next((p.id for p in await ctx.directory.people(me) if p.user_id == other), None)
