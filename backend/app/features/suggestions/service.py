"""The rules for suggesting places to two people. Someone always asks.

Nothing is sent until the asker says yes. Nobody is ever told why a place was left out, and a
refusal by one person reaches the other only as "no".
"""

import random
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, replace
from datetime import date, datetime, time, timedelta
from uuid import UUID, uuid5

from app.features.moments.models import LONGEST, Window, now
from app.features.nearby.consent import has_linked_back
from app.features.places.finder import Search
from app.features.places.models import INDIA, Kind, Place
from app.voice.context import Directory
from app.voice.errors import NotFound, Refused

from . import engine, learn
from .festivals import FESTIVALS
from .learn import Answer
from .meetings import Meetings, Offer, Picked
from .reasons import Code, reasons
from .sets import MOST_A_DAY, Card, State, SuggestionSet, Time
from .store import SetStore
from .taste_store import NeedsUnreadable, TasteStore

NOT_YET = "I can't suggest places yet. Tell me one, or leave it open."
NEEDS_HOME = "Tell me your area and city first."
TOO_MANY = "That's enough searching for today. Tell me a place, or leave it open."
NOTHING_FITS = "Nothing good at that time. Try another day or area?"
ENOUGH = "That's enough suggestions for today. Tell me a place, or leave it open."
NOT_LINKED = "I can suggest places once you have both linked in the app."
GONE = "That one is no longer on offer. Please pick another."
TOO_LATE = "Those times have passed. Please ask again."
NOT_FOUND = "We can't find those suggestions."

# How long an asker has to send a set.
_TO_SEND = timedelta(days=1)


@dataclass(frozen=True)
class CardView:
    place_id: str
    name: str
    kind: Kind
    reasons: tuple[Code, ...]


@dataclass(frozen=True)
class View:
    """A set as one of its two people may see it. No scores, and nothing of the other's."""

    id: UUID
    mine: bool
    state: State
    cards: tuple[CardView, ...]
    # Empty until it is sent.
    times: tuple[Time, ...]
    moment_id: UUID | None
    # The asker is told only yes or no, never what kind of no.
    agreed: bool | None
    place_id: str | None
    chosen_start: datetime | None


async def may_ask(
    directory: Directory,
    tastes: TasteStore,
    sets: SetStore,
    asker_id: UUID,
    person_id: UUID,
    at: datetime,
) -> None:
    """Refuses, before anything is paid for, a search that could not end in a set. What it says
    depends only on the asker, the link and what the two have been shown."""
    other_id = await _linked(directory, asker_id, person_id)
    if not (await _tastes(tastes, asker_id)).has_home:
        raise Refused(NEEDS_HOME)
    if len(await sets.of_pair(asker_id, other_id, _start_of_day(at))) >= MOST_A_DAY:
        raise Refused(ENOUGH)


async def what_to_search(
    directory: Directory,
    tastes: TasteStore,
    sets: SetStore,
    asker_id: UUID,
    person_id: UUID,
    at: datetime,
) -> Search | None:
    """What to ask the web search for these two. None when there is no kind worth looking for.

    With both homes in one city, places easy to reach from both. Otherwise only the asker's own
    area is used, and nothing says why.
    """
    other_id = await _linked(directory, asker_id, person_id)
    mine, theirs = await _tastes(tastes, asker_id), await _tastes(tastes, other_id)
    if not mine.has_home:
        return None
    today = at.astimezone(INDIA).date()
    shown = await sets.of_pair(asker_id, other_id, at - timedelta(days=learn.REST_DAYS))
    kinds = engine.kinds_to_search(mine, theirs, _history(shown), today)
    if not kinds:
        return None
    areas = {mine.home_area.casefold(): mine.home_area}
    if theirs.has_home and theirs.city.casefold() == mine.city.casefold():
        areas.setdefault(theirs.home_area.casefold(), theirs.home_area)
    return Search(
        city=mine.city,
        areas=tuple(areas[key] for key in sorted(areas)),
        kinds=kinds,
        needs=mine.needs | theirs.needs,
    )


async def make(
    directory: Directory,
    tastes: TasteStore,
    sets: SetStore,
    places: Iterable[Place],
    asker_id: UUID,
    person_id: UUID,
    windows: list[Window],
    *,
    request_id: UUID,
    at: datetime | None = None,
    festivals: Mapping[date, str] = FESTIVALS,
) -> View:
    """Cards for the asker to look at. `windows` is the time both are free. Asking twice with one
    `request_id` gives the same set."""
    at = at or now()
    set_id = uuid5(asker_id, f"suggestions {request_id}")
    if earlier := await sets.get(set_id):
        return _view(earlier, asker_id, at)
    other_id = await _linked(directory, asker_id, person_id)
    windows = [Window(max(w.start, at), w.end) for w in windows if w.end > at]
    today = at.astimezone(INDIA).date()
    mine, theirs = await _tastes(tastes, asker_id), await _tastes(tastes, other_id)
    since = at - timedelta(days=learn.REST_DAYS)
    # Not this set itself, which a tap arriving alongside may have saved by now.
    shown = await sets.of_pair(asker_id, other_id, since)
    history = _history([one for one in shown if one.id != set_id])
    found = engine.suggest(
        places, mine, theirs, windows, today=today, history=history, festivals=festivals
    )
    if not found.cards:
        raise Refused(NOTHING_FITS)
    cards = [
        Card(
            c.place.id,
            c.place.name,
            c.place.kind,
            c.score,
            c.lower,
            c.higher,
            c.festival,
            asker_reasons=reasons(mine, c.place, c.festival),
        )
        for c in found.cards
    ]
    # The order shows nothing about which scored best.
    random.Random(set_id.int).shuffle(cards)
    new = SuggestionSet(
        id=set_id,
        asker_id=asker_id,
        person_id=person_id,
        other_id=other_id,
        cards=tuple(cards),
        windows=tuple(windows),
        expires_at=min(at + _TO_SEND, max(w.end for w in windows)),
        removed=found.removed,
        engine=engine.VERSION,
        language=(await directory.profile(asker_id)).language,
        created_at=at,
        places=tuple(c.place for c in found.cards),
    )
    saved = await sets.add(new, MOST_A_DAY, _start_of_day(at))
    if saved is None:
        raise Refused(ENOUGH)
    return _view(saved, asker_id, at)


async def see(sets: SetStore, user_id: UUID, set_id: UUID, *, at: datetime | None = None) -> View:
    at = at or now()
    return _view(await _get(sets, user_id, set_id), user_id, at)


async def send(
    directory: Directory,
    tastes: TasteStore,
    sets: SetStore,
    meetings: Meetings,
    user_id: UUID,
    set_id: UUID,
    cross_out: str | None = None,
    *,
    at: datetime | None = None,
) -> View:
    """The asker crosses out one card, or none, and says yes. Only now is anything sent."""
    at = at or now()
    one = await _get(sets, user_id, set_id)
    if one.asker_id != user_id:
        raise NotFound(NOT_FOUND)
    if one.state_at(at) == "made":
        one = await _sent(directory, tastes, sets, one, cross_out, at)
    if one.state_at(at) == "expired":
        raise Refused(TOO_LATE)
    # Also on a second tap, so that a send that failed halfway is finished.
    if one.state == "sent":
        await meetings.offer(_offer(one))
    return _view(one, user_id, at)


async def pick(
    tastes: TasteStore,
    sets: SetStore,
    meetings: Meetings,
    user_id: UUID,
    set_id: UUID,
    place_id: str,
    start: datetime,
    *,
    at: datetime | None = None,
) -> Picked:
    """The other person takes one place and one time. That answers the whole thing."""
    at = at or now()
    one = await _theirs(sets, user_id, set_id)
    card = one.card(place_id)
    place = one.place(place_id)
    if card is None or place is None:
        raise Refused(GONE)
    picked = Picked(
        one.moment_id,
        one.id,
        user_id,
        place_id,
        card.name,
        start,
        _minutes(place),
    )
    if one.state == "answered" and (one.place_id, one.chosen_start) == (place_id, start):
        await meetings.settle(picked)
        return picked
    if one.state_at(at) != "sent":
        raise Refused(GONE)
    offered = any(t.start == start and place_id in t.place_ids for t in one.times)
    if not offered or start <= at or not engine.open_at(place, start):
        raise Refused(GONE)
    done = replace(
        one, state="answered", answer="yes", answered_at=at, place_id=place_id, chosen_start=start
    )
    if not await sets.move(done, "sent"):
        # Another tap got there first. If it chose the same, this one gets the same answer.
        now_is = await sets.get(one.id)
        if (now_is.place_id, now_is.chosen_start) != (place_id, start):
            raise Refused(GONE)
        await meetings.settle(picked)
        return picked
    try:
        await meetings.settle(picked)
    except Exception:
        # The moment did not take it, so they can still choose again.
        await sets.move(one, "answered")
        raise
    await _learn(tastes, user_id, "yes", card.kind, at)
    return picked


async def refuse(
    tastes: TasteStore,
    sets: SetStore,
    meetings: Meetings,
    user_id: UUID,
    set_id: UUID,
    answer: Answer,
    place_id: str | None = None,
    *,
    at: datetime | None = None,
) -> View:
    """ "None of these", "not this kind" (of the card `place_id`) or "not now"."""
    at = at or now()
    one = await _theirs(sets, user_id, set_id)
    if answer == "yes":
        raise ValueError("a yes goes through pick")
    card = one.card(place_id) if answer == "not_this_kind" else None
    if answer == "not_this_kind" and card is None:
        raise Refused(GONE)
    if one.state_at(at) == "sent":
        done = replace(one, state="answered", answer=answer, answered_at=at)
        if await sets.move(done, "sent"):
            await _learn(tastes, user_id, answer, card and card.kind, at)
        one = await _theirs(sets, user_id, set_id)
    if one.state_at(at) == "expired":
        raise Refused(TOO_LATE)
    # The first answer counts, and this one changes nothing if it was a different one.
    if one.state == "answered" and one.answer != "yes":
        await meetings.decline(one.moment_id, user_id)
    return _view(one, user_id, at)


async def record_happened(sets: SetStore, user_id: UUID, set_id: UUID, happened: bool) -> None:
    """ "Did it happen?" from either of the two. The first answer is kept."""
    one = await _get(sets, user_id, set_id)
    if one.answer == "yes" and one.happened is None:
        await sets.move(replace(one, happened=happened), "answered")


async def _sent(directory, tastes, sets, one, cross_out, at) -> SuggestionSet:
    await _linked(directory, one.asker_id, one.person_id)
    if cross_out is not None:
        # With two cards or fewer there is nothing to spare.
        if len(one.cards) < engine.CARDS or all(c.place_id != cross_out for c in one.cards):
            raise Refused("You can't cross that one out.")
        one_left = replace(one, crossed=cross_out)
    else:
        one_left = one
    kept = [p for c in one_left.left if (p := one.place(c.place_id))]
    windows = [Window(max(w.start, at), w.end) for w in one.windows if w.end > at]
    times = tuple(Time(start, ids) for start, ids in engine.offer_times(kept, windows))
    if not times:
        raise Refused(TOO_LATE)
    theirs = await _tastes(tastes, one.other_id)
    by_id = {p.id: p for p in kept}
    cards = tuple(
        replace(c, other_reasons=reasons(theirs, by_id[c.place_id], c.festival))
        if c.place_id in by_id and c.place_id != cross_out
        else c
        for c in one.cards
    )
    sent = replace(
        one_left,
        state="sent",
        cards=cards,
        times=times,
        moment_id=uuid5(one.id, "moment"),
        expires_at=times[-1].start,
    )
    if await sets.move(sent, "made"):
        return sent
    return await sets.get(one.id)


def _offer(one: SuggestionSet) -> Offer:
    kept = [p for c in one.left if (p := one.place(c.place_id))]
    return Offer(
        one.moment_id,
        one.id,
        one.asker_id,
        one.person_id,
        one.other_id,
        min((_minutes(p) for p in kept), default=engine.USUAL_VISIT),
        one.windows,
        tuple(t.start for t in one.times),
    )


def _view(one: SuggestionSet, user_id: UUID, at: datetime) -> View:
    mine = user_id == one.asker_id
    cards = one.cards if mine and one.state == "made" else one.left
    offered = {pid for t in one.times for pid in t.place_ids}
    if not mine:
        cards = tuple(c for c in cards if c.place_id in offered)
    return View(
        id=one.id,
        mine=mine,
        state=one.state_at(at),
        cards=tuple(
            CardView(c.place_id, c.name, c.kind, c.asker_reasons if mine else c.other_reasons)
            for c in cards
        ),
        times=one.times,
        moment_id=one.moment_id,
        agreed=None if one.answer is None else one.answer == "yes",
        place_id=one.place_id,
        chosen_start=one.chosen_start,
    )


def _history(shown: list[SuggestionSet]) -> engine.History:
    places: dict[str, engine.Shown] = {}
    kinds: dict[Kind, date] = {}
    for one in shown:
        day = one.created_at.astimezone(INDIA).date()
        for card in one.cards:
            rest = learn.rest_days(one.answer, card.place_id == one.crossed)
            before = places.get(card.place_id)
            # Whichever rest ends last.
            if not before or before.on + timedelta(before.rest_days) < day + timedelta(rest):
                places[card.place_id] = engine.Shown(day, rest)
            kinds[card.kind] = max(day, kinds.get(card.kind, day))
    return engine.History(places, kinds)


async def _get(sets: SetStore, user_id: UUID, set_id: UUID) -> SuggestionSet:
    """A set, only for one of its two people, and for the other only once it is sent."""
    one = await sets.get(set_id)
    if one is None or not (
        user_id == one.asker_id or (user_id == one.other_id and one.state != "made")
    ):
        raise NotFound(NOT_FOUND)
    return one


async def _theirs(sets: SetStore, user_id: UUID, set_id: UUID) -> SuggestionSet:
    one = await _get(sets, user_id, set_id)
    if user_id != one.other_id:
        raise NotFound(NOT_FOUND)
    return one


async def _linked(directory: Directory, asker_id: UUID, person_id: UUID) -> UUID:
    """The other person's account, only if each has linked the other."""
    person = await directory.person(asker_id, person_id)
    if person and person.user_id:
        if await has_linked_back(directory, asker_id, person.user_id):
            return person.user_id
    raise Refused(NOT_LINKED)


async def _tastes(tastes: TasteStore, user_id: UUID):
    try:
        return await tastes.get(user_id)
    except NeedsUnreadable:
        raise Refused(NOT_YET) from None


async def _learn(tastes: TasteStore, user_id: UUID, answer: Answer, kind, at: datetime) -> None:
    try:
        before = await tastes.get(user_id)
    except NeedsUnreadable:
        # Their answer stands. Saving over tastes we can't read would lose their needs.
        return
    after = learn.after(before, answer, kind, at.astimezone(INDIA).date())
    if after != before:
        await tastes.save(user_id, after)


def _minutes(place: Place) -> int:
    return min(int(engine.visit(place).total_seconds()), int(LONGEST.total_seconds())) // 60


def _start_of_day(at: datetime) -> datetime:
    return datetime.combine(at.astimezone(INDIA).date(), time(), INDIA)
