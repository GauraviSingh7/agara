"""The rules for linking two accounts, so that a request goes to the other person's own chat.

It takes both: one sends an invite that works once, which is their yes, and the other answers it,
which links them. An invite answered by the wrong person is undone like any other link. Either of
the two can undo it at any time.
"""

import secrets
from datetime import timedelta
from uuid import UUID

from app.features.alerts import service as alerts
from app.features.guest.service import hash_token, whatsapp_link
from app.features.moments import service as moments
from app.features.moments.models import now
from app.features.nearby.service import Nearby
from app.voice.context import VoiceContext
from app.voice.errors import Gone, NotFound, Refused
from app.voice.languages import interface
from app.voice.phone import international

from . import service
from .links_store import Invite, LinkStore, Side
from .models import Added, InvitedBy, InviteOut, LinkOut, PersonIn
from .queries import PeopleStore

VALID_FOR = timedelta(days=7)
NO_INVITE = "This invite doesn't work any more. Ask for a new one."
ALREADY = "You two are linked already."
CANNOT_LINK = "That can't be linked any more. Ask for a new invite."

# What goes into WhatsApp with the invite: who it is from, what Agara is for, what the link does,
# and a line for someone who does not know the sender. No emoji, which some versions of WhatsApp
# on a computer showed as a broken character. Said without a verb that needs the sender's gender.
_MESSAGE = {
    "hi": (
        "{nickname}, {name} की ओर से Agara पर जुड़ने का न्योता।\n"
        "Agara पर अपनों के साथ जुड़े रहिए: छोटी-छोटी बातें भेजिए और बात करने का समय तय कीजिए।\n"
        "स्वीकार करने के लिए लिंक खोलिए। इसे तभी खोलिए जब आप {name} को जानते हों।"
    ),
    "pa": (
        "{nickname}, {name} ਵੱਲੋਂ Agara 'ਤੇ ਜੁੜਨ ਦਾ ਸੱਦਾ।\n"
        "Agara 'ਤੇ ਆਪਣਿਆਂ ਨਾਲ ਜੁੜੇ ਰਹੋ: ਨਿੱਕੀਆਂ-ਨਿੱਕੀਆਂ ਗੱਲਾਂ ਭੇਜੋ ਅਤੇ ਗੱਲ ਕਰਨ ਦਾ ਸਮਾਂ ਤੈਅ ਕਰੋ।\n"
        "ਮਨਜ਼ੂਰ ਕਰਨ ਲਈ ਲਿੰਕ ਖੋਲ੍ਹੋ। ਇਹ ਉਦੋਂ ਹੀ ਖੋਲ੍ਹੋ ਜਦੋਂ ਤੁਸੀਂ {name} ਨੂੰ ਜਾਣਦੇ ਹੋਵੋ।"
    ),
    "mr": (
        "{nickname}, {name} यांच्याकडून Agara वर जोडण्याचे आमंत्रण.\n"
        "Agara वर आपल्या माणसांशी जोडलेले राहा: छोट्या छोट्या गोष्टी पाठवा आणि बोलण्याची वेळ ठरवा.\n"
        "स्वीकारण्यासाठी लिंक उघडा. तुम्ही {name} यांना ओळखत असाल तरच ती उघडा."
    ),
    # Bengali verbs do not change with the sender, so this one can say who did it.
    "bn": (
        "{nickname}, {name} Agara-য় আপনাকে যুক্ত হওয়ার আমন্ত্রণ জানিয়েছেন।\n"
        "Agara-য় প্রিয়জনদের কাছাকাছি থাকুন: ছোট ছোট কথা পাঠান আর কথা বলার সময় ঠিক করুন।\n"
        "গ্রহণ করতে লিংকটা খুলুন। শুধু তখনই খুলুন যদি আপনি {name}-কে চেনেন।"
    ),
    "en": (
        "Hi {nickname}, {name} has invited you to link on Agara, where the people you love stay "
        "close, share small thoughts and find a time to talk.\n"
        "Open the link to accept. Only do this if you know {name}."
    ),
}


async def invite(
    ctx: VoiceContext, people: PeopleStore, links: LinkStore, me: UUID, person_id: UUID
) -> InviteOut:
    """Make a link to send. The last one for this person stops working."""
    person = await service.own(people, me, person_id)
    if person.linked_id:
        raise Refused(ALREADY)
    if any(row.answered_person == person_id for row in await links.of(me)):
        raise Refused("You have answered their invite. They only have to confirm it.")
    token = secrets.token_urlsafe(32)
    new = Invite(me, person_id, hash_token(token), now() + VALID_FOR)
    await links.invite(new)
    # After the #, which a browser never sends to a server, so it is in no log.
    url = f"{ctx.settings.public_url.rstrip('/')}/link#{token}"
    name = (await ctx.directory.profile(me)).name
    line = _MESSAGE[interface(person.language)]
    message = f"{line.format(nickname=person.nickname, name=name)}\n\n{url}"
    phone = international(person.phone) if person.has_whatsapp else None
    return InviteOut(
        url=url, whatsapp_url=whatsapp_link(message, phone), expires_at=new.expires_at
    )


async def look(ctx: VoiceContext, links: LinkStore, me: UUID, token: str) -> InvitedBy:
    """Who sent this invite. Looking changes nothing."""
    found = await _open(ctx, links, me, token)
    profile = await ctx.directory.profile(found.owner_id)
    return InvitedBy(name=profile.name)


async def answer(
    ctx: VoiceContext,
    people: PeopleStore,
    links: LinkStore,
    nearby: Nearby,
    me: UUID,
    token: str,
    person_id: UUID | None,
    nickname: str | None,
) -> None:
    """Say who the sender is in your own circle, and the two are linked: sending the invite was the
    sender's yes. With no `person_id`, they are added to it."""
    found = await _open(ctx, links, me, token)
    if person_id:
        person = await service.own(people, me, person_id)
        if person.linked_id or any(row.answered_person == person_id for row in await links.of(me)):
            raise Refused(f"{person.nickname} is linked to another account. Choose someone else.")
    else:
        sender = await ctx.directory.profile(found.owner_id)
        new = PersonIn(nickname=nickname or sender.name, language=sender.language)
        person = await service.add(ctx, people, me, new)
    if not await links.answer(found.id, me, person.id):
        if not person_id:
            await people.delete(me, person.id)
        raise Gone(NO_INVITE)
    sides = await links.link(found.owner_id, found.person_id, found.id)
    if sides is None:
        # Something linked one of the two a moment before.
        await links.drop(me, person.id)
        if not person_id:
            await people.delete(me, person.id)
        raise Refused(CANNOT_LINK)
    # What they once allowed each other, before they were unlinked, is asked for again.
    await _forget_permissions(ctx, nearby, *sides)
    # The one who sent it never said yes to this person, so the bell tells them.
    await alerts.linked(ctx, found.owner_id, found.person_id, found.id)


async def confirm(
    ctx: VoiceContext,
    people: PeopleStore,
    links: LinkStore,
    nearby: Nearby,
    me: UUID,
    person_id: UUID,
    invite_id: UUID,
) -> None:
    """The one who sent the invite says that the right person answered it. `invite_id` is the one
    they were shown, so that an answer to a newer invite is never confirmed unseen."""
    await service.own(people, me, person_id)
    sides = await links.link(me, person_id, invite_id)
    if sides is None:
        raise Refused("That can't be linked any more. Please look again.")
    # What they once allowed each other, before they were unlinked, is asked for again.
    await _forget_permissions(ctx, nearby, *sides)
    await alerts.linked(ctx, me, person_id, invite_id)


async def undo(
    ctx: VoiceContext,
    people: PeopleStore,
    links: LinkStore,
    nearby: Nearby,
    me: UUID,
    person_id: UUID,
) -> None:
    """Unlink. Before the two are linked: take back the invite, or say no to who answered."""
    await service.own(people, me, person_id)
    await links.drop(me, person_id)
    sides = await links.linked(me, person_id)
    if sides is None:
        return
    # The calls go first, so that if something fails they are still linked, and can try again.
    await _call_off(ctx, *sides)
    await links.unlink(me, person_id)
    for side in sides:
        await ctx.weekly.delete(side.owner_id, side.person_id)
    await _forget_permissions(ctx, nearby, *sides)
    # Anything asked in the moment between.
    await _call_off(ctx, *sides)


async def states(
    ctx: VoiceContext, people: PeopleStore, links: LinkStore, me: UUID
) -> list[LinkOut]:
    """How things stand with each person who is linked, or about to be."""
    found = []
    invites = await links.of(me)
    for person in await people.all(me):
        if state := await _state(ctx, person, invites):
            found.append(state)
    return found


async def _state(ctx: VoiceContext, person: Added, invites: list[Invite]) -> LinkOut | None:
    out = LinkOut(person_id=person.id, nickname=person.nickname, state="linked")
    if person.linked_id:
        return out
    # First of all, as each may have answered the other's, and one of them has to say yes.
    sent = next((row for row in invites if row.person_id == person.id), None)
    if sent and sent.answered_by:
        name = (await ctx.directory.profile(sent.answered_by)).name
        changes = {"state": "answered", "answered_name": name, "invite_id": sent.id}
        return out.model_copy(update=changes)
    if any(row.answered_person == person.id for row in invites):
        return out.model_copy(update={"state": "waiting"})
    if sent and sent.is_open:
        return out.model_copy(update={"state": "invited"})
    return None


async def _open(ctx: VoiceContext, links: LinkStore, me: UUID, token: str) -> Invite:
    found = await links.by_token(hash_token(token))
    if found is None:
        raise NotFound(NO_INVITE)
    if found.owner_id == me:
        raise Refused("This is your own invite. Send it to the person it is for.")
    if found.answered_by == me:
        raise Refused("You have answered this invite. They only have to confirm it.")
    if not found.is_open:
        raise Gone(NO_INVITE)
    if any(p.user_id == found.owner_id for p in await ctx.directory.people(me)):
        raise Refused(ALREADY)
    return found


async def _call_off(ctx: VoiceContext, mine: Side, theirs: Side) -> None:
    """Every call and question between the two accounts that is still ahead."""
    for moment in await ctx.moments.between(mine.owner_id, theirs.owner_id):
        if moment.is_ahead:
            await moments.withdraw(ctx, moment)
    # Older questions are closed without a word, so that nobody's agent takes them up again.
    await ctx.moments.shut_between(mine.owner_id, theirs.owner_id)


async def _forget_permissions(
    ctx: VoiceContext, nearby: Nearby, mine: Side, theirs: Side
) -> None:
    for one, other in ((mine, theirs), (theirs, mine)):
        await ctx.allowed.remove(one.owner_id, other.owner_id)
        await ctx.offers.stop(one.owner_id, other.owner_id)
        await ctx.board.forget_me_too(one.owner_id, other.owner_id)
        await nearby.store.switch_off(one.owner_id, other.owner_id)
