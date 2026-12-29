"""One visit: a new Aarav with friends of his own, so that no two visitors share anything."""

from datetime import datetime, time, timedelta
from uuid import UUID, uuid4

from app.agent.times import When
from app.calendar.samples import SampleCalendars
from app.features.alerts import service as alerts
from app.features.auth.models import Account
from app.features.auth.queries import AccountStore
from app.features.board.store import Item
from app.features.calls import talks
from app.features.chat.demo import add_demo_chat
from app.features.chat.models import ChatMessage, ReminderCard
from app.features.circle.models import Added
from app.features.circle.queries import PeopleStore
from app.features.memories import service as memories
from app.features.memories.models import Fact
from app.features.moments.models import now
from app.features.reminders.store import Reminder
from app.voice.context import INDIA, VoiceContext
from app.voice.errors import Refused

from .agreed import ask_meera, meet_kabir
from .people import FRIENDS, KABIR, MEERA, RELATIVES, RIYA, VISITOR, Friend, Visitor

# Everything is in memory until the next restart, so there is an end to it.
MOST_VISITS = 1000
QUIET_FROM, QUIET_UNTIL = time(23), time(7)


class Visits:
    def __init__(
        self,
        ctx: VoiceContext,
        accounts: AccountStore,
        people: PeopleStore,
        calendars: SampleCalendars,
    ):
        self._ctx, self._accounts, self._people = ctx, accounts, people
        self._calendars = calendars
        self._count = 0

    async def start(self) -> list[tuple[UUID, str]]:
        """Everyone the visitor can be, themselves first."""
        if self._count >= MOST_VISITS:
            raise Refused("The demo is full right now. Please try again later.")
        self._count += 1
        me = await self._join(VISITOR)
        circle = {row.name: await self._know(me, row) for row in RELATIVES}
        friends, theirs = {}, {}
        for friend in FRIENDS:
            friends[friend.name] = user_id = await self._join(friend)
            circle[friend.name] = await self._know(me, friend, user_id)
            theirs[friend.name] = await self._know(user_id, VISITOR, me)
            if friend.agrees_alone:
                await self._ctx.allowed.add(user_id, me)
        await self._fill_boards(me, friends)
        await self._remember(me, circle)
        await add_demo_chat(self._ctx, me, friends[RIYA.name], way="meet")
        for moment in await self._ctx.moments.agreed(me):
            url = await self._calendars.book(moment)
            await self._ctx.moments.set_join_url(moment.id, url)
        for friend in FRIENDS:
            await self._live(friend, friends[friend.name], theirs[friend.name])
        await meet_kabir(self._ctx, me, circle[KABIR.name], friends[KABIR.name])
        await ask_meera(self._ctx, me, circle[MEERA.name], friends[MEERA.name])
        return [(me, VISITOR.name), *((user_id, name) for name, user_id in friends.items())]

    async def _join(self, who: Visitor | Friend) -> UUID:
        user_id = uuid4()
        await self._accounts.save(
            Account(
                user_id=user_id,
                name=who.name,
                agent_name=getattr(who, "agent_name", VISITOR.agent_name),
                language=who.language,
                gender=who.gender,
                phone=None,
                time_zone=INDIA.key,
                quiet_from=QUIET_FROM,
                quiet_until=QUIET_UNTIL,
                sarvam_agreed_at=now(),
            )
        )
        self._calendars.fill(user_id, who.week)
        return user_id

    async def _know(self, owner_id: UUID, who, user_id: UUID | None = None) -> UUID:
        """Put them in the owner's circle. No numbers: a made-up one may be somebody's."""
        person = Added(
            owner_id=owner_id,
            nickname=who.name,
            language=who.language,
            gender=who.gender,
            phone=None,
            has_whatsapp=getattr(who, "has_whatsapp", True),
            rhythm=getattr(who, "rhythm", RIYA.rhythm),
            linked_id=user_id,
        )
        await self._people.save(person)
        return person.id

    async def _fill_boards(self, me: UUID, friends: dict[str, UUID]) -> None:
        board, at = self._ctx.board, now() - timedelta(days=9)
        mine = {}
        for wanted in reversed(VISITOR.board):
            item = Item(owner_id=me, created_at=at, **wanted.model_dump())
            mine[item.title] = item.id
            await board.add(item)
            at += timedelta(hours=7)
        for friend in FRIENDS:
            for wanted in reversed(friend.board):
                item = Item(owner_id=friends[friend.name], created_at=at, **wanted.model_dump())
                await board.add(item)
                at += timedelta(hours=7)
            # Their newest one rings the bell.
            await alerts.put_up(self._ctx, item)
            for title in friend.me_too:
                await board.me_too(mine[title], friends[friend.name], True)

    async def _live(self, friend: Friend, user_id: UUID, visitor: UUID) -> None:
        """What a friend told their own agent, for when the visitor looks at the app as them."""
        ctx, began = self._ctx, now() - timedelta(hours=2)
        tomorrow = now().astimezone(INDIA).date() + timedelta(days=1)
        reminder = Reminder(
            owner_id=user_id, what=friend.reminder, at=datetime.combine(tomorrow, time(9), INDIA)
        )
        await ctx.reminders.save(reminder)
        await ctx.chat.add(
            ChatMessage(owner_id=user_id, author="me", words=friend.says, created_at=began)
        )
        await ctx.chat.add(
            ChatMessage(
                owner_id=user_id,
                author="agent",
                card=ReminderCard(reminder_id=reminder.id),
                created_at=began + timedelta(seconds=5),
            )
        )
        note = Fact(owner_id=user_id, person_id=visitor, kind="written", words=friend.note)
        await memories.keep(ctx, note)
        await talks.store().record(user_id, visitor, now() - timedelta(days=5))

    async def _remember(self, me: UUID, circle: dict[str, UUID]) -> None:
        ctx, here = self._ctx, now().astimezone(INDIA)

        def at(days: int, hour: int) -> datetime:
            return datetime.combine(here.date() + timedelta(days=days), time(hour), INDIA)

        for name, kind, words, when in (
            ("Riya", "good_time", "Riya prefers evenings", When(part="evening")),
            ("Kabir", "note", "Kabir's birthday is on 14 January", When()),
            ("Meera", "note", "Meera is training for a half marathon", When()),
            ("Nana", "good_time", "Nana likes to talk in the morning", When(part="morning")),
            ("Dadi", "written", "Ask Dadi for her mango pickle recipe", When()),
        ):
            fact = Fact(owner_id=me, person_id=circle[name], kind=kind, words=words, when=when)
            await memories.keep(ctx, fact)
            await memories.remind_of_birthday(ctx, fact, here)
        for what, when in (
            ("Order marigolds for Dadi's puja", at(1, 10)),
            ("Pay Nana's phone bill", at(3, 12)),
            ("Find a book for Riya", None),
        ):
            await ctx.reminders.save(Reminder(owner_id=me, what=what, at=when))
        call = Reminder(owner_id=me, what="Call Nana", at=at(2, 10), person_id=circle["Nana"])
        await ctx.reminders.save(call)
        await self._calendars.keep_own(me, call.id, call.what, call.at)
        for name, days in (("Riya", 4), ("Dadi", 3), ("Kabir", 12), ("Meera", 6), ("Nana", 30)):
            await talks.store().record(me, circle[name], now() - timedelta(days=days))
