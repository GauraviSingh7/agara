"""Puts something into a person's chat that they did not ask for, such as an answer."""

from uuid import UUID, uuid5

from app.features.alerts.service import news
from app.features.thoughts.models import Thought
from app.voice.context import VoiceContext

from .models import Card, ChatMessage, TalkedCard, ThoughtCard


def message_of(about: UUID, event: str, user_id: UUID) -> UUID:
    """The chat message that `tell` puts there for this, so that the bell can point at it."""
    return uuid5(about, f"{event}:{user_id}")


async def tell(ctx: VoiceContext, user_id: UUID, card: Card, about: UUID, event: str) -> None:
    """`about` and `event` together happen once, so saying it twice adds nothing."""
    message_id = message_of(about, event, user_id)
    await ctx.chat.add(ChatMessage(id=message_id, owner_id=user_id, author="agent", card=card))
    if isinstance(card, TalkedCard):
        await news(ctx, user_id, card.person_id, "talked", message_id, message_id)


async def tell_reply(ctx: VoiceContext, reply: Thought) -> None:
    """A guest answered, and the words of the answer are written."""
    card = ThoughtCard(thought_id=reply.id, owner_id=reply.owner_id)
    await tell(ctx, reply.owner_id, card, reply.id, "replied")
    told = message_of(reply.id, "replied", reply.owner_id)
    await news(ctx, reply.owner_id, reply.person_id, "reply", reply.id, told)
