from dataclasses import fields, replace
from datetime import timedelta
from uuid import uuid4

import pytest

from app.features.suggestions import service
from app.features.suggestions.taste_store import MemoryTastes, NeedsUnreadable
from app.features.suggestions.tastes import Tastes
from app.voice.errors import NotFound, Refused

from .cases import at, gap
from .world import NINE, OM, RIYA, RIYA_FOR_OM, STRANGER, UNLINKED, World


@pytest.fixture
def world():
    return World()


async def refused(call, message):
    with pytest.raises(Refused) as error:
        await call
    assert str(error.value) == message


async def test_no_places_found_gives_no_set():
    world = World(places=[])
    await refused(world.make(), service.NOTHING_FITS)
    assert world.sets.rows == {}


async def test_from_cards_to_a_place_and_a_time(world):
    made = await world.make()
    assert made.mine and made.state == "made" and not made.times
    assert len({c.kind for c in made.cards}) == 3
    assert world.moments.offers == {}

    crossed = made.cards[1].place_id
    sent = await world.send(made.id, crossed)
    assert sent.state == "sent" and len(sent.cards) == 2
    offer = world.moments.offers[sent.moment_id]
    assert (offer.asker_id, offer.other_id, offer.minutes) == (OM, RIYA, 60)
    assert 1 <= len(offer.options) <= 3

    theirs = await world.see(made.id, RIYA)
    assert not theirs.mine and crossed not in {c.place_id for c in theirs.cards}
    picked = await world.pick(theirs)
    assert world.moments.settled[sent.moment_id] == picked
    assert picked.place_name == picked.place_id.replace("-", " ").title() and picked.minutes == 60
    done = await world.see(made.id, OM)
    assert (done.state, done.agreed, done.place_id) == ("answered", True, picked.place_id)
    kind = next(c.kind for c in theirs.cards if c.place_id == picked.place_id)
    assert (await world.tastes.get(RIYA)).points(kind) == 55
    assert (await world.tastes.get(OM)).learned == {}


async def test_no_view_carries_a_score_or_anything_of_the_others():
    names = {f.name for f in fields(service.View)} | {f.name for f in fields(service.CardView)}
    assert not names & {"score", "lower", "higher", "removed", "needs", "other_reasons", "crossed"}


async def test_each_sees_only_their_own_reasons(world):
    await world.tastes.save(OM, Tastes(favourites=("cafe",)))
    await world.tastes.save(RIYA, Tastes(favourites=("meal",)))
    sent = await world.sent()
    theirs = await world.see(sent.id, RIYA)
    assert _liked(sent) == {"cafe"} and _liked(theirs) == {"meal"}


def _liked(view):
    return {c.kind for c in view.cards if "YOU_LIKE_KIND" in c.reasons}


async def test_who_may_do_what(world):
    made = await world.make()
    for user in (RIYA, STRANGER):
        with pytest.raises(NotFound):
            await world.see(made.id, user)
    with pytest.raises(NotFound):
        await world.refuse(made.id, "not_now")
    sent = await world.send(made.id)
    with pytest.raises(NotFound):
        await world.see(made.id, STRANGER)
    with pytest.raises(NotFound):
        await world.send(made.id, user=RIYA)
    with pytest.raises(NotFound):
        await world.pick(sent, user=OM)
    with pytest.raises(NotFound):
        await world.refuse(made.id, "not_now", user=OM)


@pytest.mark.parametrize("person", [UNLINKED, None])
async def test_only_for_two_who_linked_both_ways(world, person):
    if person is None:
        world.directory.circles[RIYA] = []
        await refused(world.make(), service.NOT_LINKED)
    else:
        await refused(world.make(person=person), service.NOT_LINKED)


async def test_double_taps_change_nothing(world):
    request = uuid4()
    made = await world.make(request_id=request)
    assert await world.make(request_id=request) == made
    assert len(world.sets.rows) == 1
    sent = await world.send(made.id, made.cards[0].place_id)
    # A second tap with another card crossed out: the first one counted.
    assert await world.send(made.id, made.cards[1].place_id) == sent
    assert len(world.moments.offers) == 1
    theirs = await world.see(made.id, RIYA)
    picked = await world.pick(theirs)
    assert await world.pick(theirs) == picked
    kind = next(c.kind for c in theirs.cards if c.place_id == picked.place_id)
    assert (await world.tastes.get(RIYA)).points(kind) == 55
    with pytest.raises(Refused):
        await world.pick(theirs, theirs.times[0].place_ids[-1])


async def test_crossing_out_needs_a_third_card():
    world = World(places=NINE[:4])
    made = await world.make()
    assert len(made.cards) == 2
    with pytest.raises(Refused):
        await world.send(made.id, made.cards[0].place_id)
    assert (await world.send(made.id)).state == "sent"


async def test_three_sets_a_day_for_the_pair_with_new_places_each_time(world):
    seen = []
    for asker in (True, False, True):
        if asker:
            view = await world.make()
        else:
            view = await world.make(RIYA, world.directory.circles[RIYA][0])
        seen += [c.place_id for c in view.cards]
    assert len(set(seen)) == 9
    world.places = [*NINE, *(_copy(p) for p in NINE)]
    await refused(world.make(), service.ENOUGH)
    world.now = at(10, days=1)
    assert (await world.make(windows=gap(days=1))).cards


def _copy(place):
    return replace(place, id=f"other-{place.id}")


async def test_shown_places_rest_56_days_or_14_after_not_now():
    world = World(places=NINE[:1])
    sent = await world.sent()
    await world.refuse(sent.id, "not_now")
    world.now = at(10, days=13)
    await refused(world.make(windows=gap(days=13)), service.NOTHING_FITS)
    world.now = at(10, days=14)
    sent = await world.send((await world.make(windows=gap(days=14))).id)
    await world.refuse(sent.id, "none_of_these")
    world.now = at(10, days=41)
    await refused(world.make(windows=gap(days=41)), service.NOTHING_FITS)


@pytest.mark.parametrize("answer", ["none_of_these", "not_this_kind", "not_now"])
async def test_each_way_of_saying_no(world, answer):
    sent = await world.sent()
    card = sent.cards[0]
    place_id = card.place_id if answer == "not_this_kind" else None
    view = await world.refuse(sent.id, answer, place_id)
    assert (view.state, view.agreed) == ("answered", False)
    assert await world.refuse(sent.id, answer, place_id) == view
    assert world.moments.declined == {sent.moment_id}
    # The asker learns only that it was a no.
    assert (await world.see(sent.id, OM)).agreed is False
    tastes = await world.tastes.get(RIYA)
    if answer == "not_this_kind":
        assert tastes.points(card.kind) == 42 and card.kind in tastes.paused
    else:
        assert tastes == Tastes(home_area="Indiranagar", city="Bengaluru")
    with pytest.raises(Refused):
        await world.pick(sent)


async def test_silence_expires_and_teaches_nothing(world):
    made = await world.make()
    world.now = at(10, days=1)
    assert (await world.see(made.id, OM)).state == "expired"
    await refused(world.send(made.id), service.TOO_LATE)
    assert world.moments.offers == {}

    world.now = at(10)
    sent = await world.sent()
    world.now = sent.times[-1].start + timedelta(minutes=1)
    assert (await world.see(sent.id, RIYA)).state == "expired"
    with pytest.raises(Refused):
        await world.pick(sent)
    await refused(world.refuse(sent.id, "not_now"), service.TOO_LATE)
    assert all(not one.learned and not one.paused for one in world.tastes.rows.values())


async def test_a_moment_that_refuses_the_time_leaves_the_choice_open(world):
    sent = await world.sent()
    world.moments.refuses = True
    with pytest.raises(Refused):
        await world.pick(sent)
    assert (await world.see(sent.id, RIYA)).state == "sent"
    assert all(not one.learned for one in world.tastes.rows.values())
    world.moments.refuses = False
    assert await world.pick(sent)


async def test_a_send_that_failed_halfway_is_finished_by_tapping_again(world):
    made = await world.make()
    working = world.moments.offer

    async def down(offer):
        raise RuntimeError("down")

    world.moments.offer = down
    with pytest.raises(RuntimeError):
        await world.send(made.id)
    world.moments.offer = working
    await world.send(made.id)
    assert len(world.moments.offers) == 1


async def test_a_place_and_time_that_were_not_offered(world):
    sent = await world.sent()
    with pytest.raises(Refused):
        await world.pick(sent, "cafe-9")
    with pytest.raises(Refused):
        await world.pick(sent, start=at(3))


async def test_needs_we_cannot_read_stop_everything():
    class Locked(MemoryTastes):
        async def get(self, user_id):
            raise NeedsUnreadable

    await refused(World(tastes=Locked()).make(), service.NOT_YET)


async def test_did_it_happen(world):
    sent = await world.sent()
    await world.pick(sent)
    await service.record_happened(world.sets, RIYA, sent.id, True)
    await service.record_happened(world.sets, OM, sent.id, False)
    assert world.sets.rows[sent.id].happened is True


async def _search(world, mine: Tastes, theirs: Tastes):
    world.tastes.rows = {OM: mine, RIYA: theirs}
    return await service.what_to_search(
        world.directory, world.tastes, world.sets, OM, RIYA_FOR_OM.id, world.now
    )


def home(area="Indiranagar", city="Bengaluru", **more):
    return Tastes(home_area=area, city=city, **more)


async def test_both_areas_are_searched_only_for_two_in_one_city(world):
    both = await _search(world, home(), home("Basavanagudi", "bengaluru"))
    assert (both.city, both.areas) == ("Bengaluru", ("Basavanagudi", "Indiranagar"))
    # The other way round it reads the same, so the order says nothing about whose each is.
    other = await _search(world, home("Basavanagudi"), home("Indiranagar"))
    assert other.areas == both.areas
    for theirs in (Tastes(), home("Gomti Nagar", "Lucknow"), home("indiranagar")):
        assert (await _search(world, home(), theirs)).areas == ("Indiranagar",)
    assert await _search(world, Tastes(), home()) is None


async def test_either_persons_need_is_asked_for(world):
    search = await _search(
        world, home(needs=frozenset({"veg"})), home(needs=frozenset({"step_free"}))
    )
    assert search.needs == {"veg", "step_free"}


async def test_asking_is_refused_before_anything_is_paid_for(world):
    async def may():
        await service.may_ask(
            world.directory, world.tastes, world.sets, OM, RIYA_FOR_OM.id, world.now
        )

    await may()
    for _ in range(3):
        await world.make()
    await refused(may(), service.ENOUGH)
    world.tastes.rows[OM] = Tastes()
    await refused(may(), service.NEEDS_HOME)
