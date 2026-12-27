"""Two linked people, made-up places and a stand-in for moments, for the service tests."""

from uuid import UUID, uuid4

from app.features.suggestions import service
from app.features.suggestions.store import MemorySets
from app.features.suggestions.taste_store import MemoryTastes
from app.features.suggestions.tastes import Tastes
from app.voice.context import Person, Profile
from app.voice.errors import Refused

from .cases import at, gap, place

OM, RIYA, STRANGER = UUID(int=1), UUID(int=2), UUID(int=3)
RIYA_FOR_OM = Person(UUID(int=21), "Riya", "en-IN", user_id=RIYA)
OM_FOR_RIYA = Person(UUID(int=22), "Om", "en-IN", user_id=OM)
UNLINKED = Person(UUID(int=23), "Dadi", "hi-IN")

# Nine places, so that three sets in a day can each have their own.
NINE = [
    place(f"{kind}-{n}", kind, ("quiet",), hours="daily 09-22", visit=60)
    for kind in ("cafe", "meal", "market")
    for n in (1, 2, 3)
]


class Circles:
    def __init__(self):
        self.circles = {OM: [RIYA_FOR_OM, UNLINKED], RIYA: [OM_FOR_RIYA]}

    async def person(self, owner_id, person_id):
        return next((p for p in self.circles.get(owner_id, []) if p.id == person_id), None)

    async def people(self, owner_id):
        return self.circles.get(owner_id, [])

    async def profile(self, owner_id):
        return Profile("Someone", "en-IN")


class Moments:
    def __init__(self):
        self.offers, self.settled, self.declined = {}, {}, set()
        self.refuses = False

    async def offer(self, offer):
        self.offers.setdefault(offer.moment_id, offer)

    async def settle(self, picked):
        if self.refuses:
            raise Refused("That time is no longer free.")
        self.settled.setdefault(picked.moment_id, picked)

    async def decline(self, moment_id, user_id):
        self.declined.add(moment_id)


class World:
    def __init__(self, sets=None, tastes=None, places=NINE):
        self.directory, self.moments = Circles(), Moments()
        self.sets = MemorySets() if sets is None else sets
        self.tastes = MemoryTastes() if tastes is None else tastes
        if tastes is None:
            for user in (OM, RIYA):
                self.tastes.rows[user] = Tastes(home_area="Indiranagar", city="Bengaluru")
        self.places = places
        self.now = at(10)

    async def make(self, asker=OM, person=RIYA_FOR_OM, request_id=None, windows=None):
        return await service.make(
            self.directory,
            self.tastes,
            self.sets,
            self.places,
            asker,
            person.id,
            windows or gap(),
            request_id=request_id or uuid4(),
            at=self.now,
        )

    async def send(self, set_id, cross_out=None, user=OM):
        return await service.send(
            self.directory,
            self.tastes,
            self.sets,
            self.moments,
            user,
            set_id,
            cross_out,
            at=self.now,
        )

    async def sent(self):
        return await self.send((await self.make()).id)

    async def pick(self, view, place_id=None, start=None, user=RIYA):
        time = view.times[0]
        return await service.pick(
            self.tastes,
            self.sets,
            self.moments,
            user,
            view.id,
            place_id or time.place_ids[0],
            start or time.start,
            at=self.now,
        )

    async def refuse(self, set_id, answer, place_id=None, user=RIYA):
        return await service.refuse(
            self.tastes, self.sets, self.moments, user, set_id, answer, place_id, at=self.now
        )

    async def see(self, set_id, user):
        return await service.see(self.sets, user, set_id, at=self.now)
