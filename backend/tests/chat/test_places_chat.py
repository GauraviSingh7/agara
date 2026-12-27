"""Places for two to meet, through the app: ask, cross out, send, pick, and every way out.

The places are made up and count as checked today. The real list has none that does.
"""

import json
import re
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import datetime, timedelta

import psycopg
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.agent.in_person import asks_to_meet
from app.db.pool import make_pool
from app.features.chat.queries import PostgresChat
from app.features.home.api import router as home_router
from app.features.memories.sealed import Seal
from app.features.moments.allowed import PostgresAllowed
from app.features.moments.models import now
from app.features.moments.queries import PostgresMoments
from app.features.places.data import load
from app.features.places.hours import read_week
from app.features.places.rules import today_in_india
from app.features.suggestions import service
from app.features.suggestions.context import Suggestions
from app.features.suggestions.store import MemorySets, PostgresSets
from app.features.suggestions.taste_store import MemoryTastes, PostgresTastes
from app.features.suggestions.tastes import Tastes
from app.features.thoughts.queries import PostgresThoughts
from app.voice.context import NoCalendars
from app.voice.install import _suggestions, install_voice
from app.voice.settings import VoiceSettings

from ..conftest import OM, RIYA, TZ, user_from_header
from ..places.made_up import made_up
from .conftest import RIYA_FRIEND, cards

FIND = "Find us a nice cafe with Riya tomorrow"
ON_SATURDAY = "Find us a nice cafe with Riya on Saturday"
NAMES = ("chai-ghar", "dosa-point", "kitab-gali")


def made_up_places(**facts):
    today = today_in_india()
    open_all_day = read_week("daily 08-23")
    return [
        made_up(name, checked_on=today, kind=kind, hours=open_all_day, visit_minutes=60, **facts)
        for name, kind in zip(NAMES, ("cafe", "meal", "market"), strict=True)
    ]


class Booked(NoCalendars):
    def __init__(self):
        self.moments = []

    async def book(self, moment):
        self.moments.append(moment)


class As:
    """One client, as one person."""

    def __init__(self, client: TestClient, user: int):
        self._client, self._headers = client, {"x-user": str(user)}

    def get(self, url):
        return self._client.get(url, headers=self._headers)

    def post(self, url, **send):
        return self._client.post(url, headers=self._headers, **send)

    def put(self, url, **send):
        return self._client.put(url, headers=self._headers, **send)


@pytest.fixture
def kept():
    return Suggestions(MemoryTastes(), MemorySets(), made_up_places())


@pytest.fixture(params=["memory"])
def where(request):
    """The flows marked for it run on Postgres too."""
    return request.param


@pytest.fixture
def two(context, kept, where, request):
    """Om and Riya, linked, with a list that has places we may suggest."""
    context.suggestions, context.calendars, pool = kept, Booked(), None
    if where == "postgres":
        url = request.getfixturevalue("database_url")
        with psycopg.connect(url, autocommit=True) as db:
            db.execute("insert into auth.users values (%s), (%s)", (OM, RIYA))
        pool = make_pool(url)
        context.chat, context.moments = PostgresChat(pool), PostgresMoments(pool)
        context.thoughts, context.allowed = PostgresThoughts(pool), PostgresAllowed(pool)
        kept.sets, kept.tastes = PostgresSets(pool), PostgresTastes(pool, Seal(None))

    @asynccontextmanager
    async def lifespan(_):
        if pool:
            await pool.open()
        yield
        if pool:
            await pool.close()

    app = FastAPI(lifespan=lifespan)
    install_voice(app, context, user_from_header)
    app.include_router(home_router)
    with TestClient(app) as client:
        yield As(client, 1), As(client, 2)


@pytest.fixture
def om(two):
    return two[0]


@pytest.fixture
def riya(two):
    return two[1]


both_stores = pytest.mark.parametrize("where", ["memory", "postgres"])


@pytest.fixture
def find(say):
    """The plan card for a meeting with the place left open."""

    def _find(client, words=FIND, **filled):
        filled = {"day": "tomorrow", "where": "not_said"} | filled
        answer = say(client, words, **filled)
        assert answer.status_code == 201, answer.text
        return answer.json()[1]

    return _find


@pytest.fixture
def made(om, find):
    """The asker's message once places are on it."""

    def _made(client=None):
        client = client or om
        plan = find(client)
        answer = client.post(f"/v1/chat/messages/{plan['id']}/suggest")
        assert answer.status_code == 200, answer.text
        return answer.json()

    return _made


@pytest.fixture
def sent(om, made):
    def _sent():
        card = made()["card"]
        return ok(om.post(url(card, "send"), json={"cross_out": None}))

    return _sent


def url(card, what):
    return f"/v1/suggestions/{card['set_id']}/{what}"


def ok(answer) -> dict:
    assert answer.status_code == 200, answer.text
    return answer.json()


def pick(client, card, number=0, place_id=None):
    time = card["times"][number]
    body = {"place_id": place_id or time["place_ids"][0], "start": time["start"]}
    return client.post(url(card, "pick"), json=body)


def hers(riya) -> dict:
    return next(card for card in cards(riya) if card["kind"] == "suggestions")


def when(start: str) -> datetime:
    return datetime.fromisoformat(start)


@both_stores
def test_ask_cross_out_send_pick_and_both_see_it_agreed(om, riya, find, context, kept):
    plan = find(om, ON_SATURDAY, day="saturday")
    assert plan["card"]["can_suggest"] is True

    suggest = f"/v1/chat/messages/{plan['id']}/suggest"
    message = ok(om.post(suggest))
    card = message["card"]
    assert (card["kind"], card["state"], card["mine"], card["nickname"]) == (
        "suggestions",
        "made",
        True,
        "Riya",
    )
    assert len(card["cards"]) == 3 and card["times"] == [] and card["asks_tastes"] is True
    assert card["cards"][0]["map_url"].startswith("https://www.google.com/maps/")
    # A second tap, and nothing has reached Riya.
    assert ok(om.post(suggest)) == message and cards(riya) == []

    crossed = card["cards"][1]["place_id"]
    after = ok(om.post(url(card, "send"), json={"cross_out": crossed}))
    assert after["state"] == "sent" and len(after["cards"]) == 2 and after["times"]
    assert ok(om.post(url(card, "send"), json={"cross_out": None})) == after

    # Her one card: the places, and no bare question.
    [asked] = cards(riya)
    assert (asked["kind"], asked["mine"], asked["nickname"]) == ("suggestions", False, "Omi")
    assert crossed not in {one["place_id"] for one in asked["cards"]}
    assert {when(time["start"]).astimezone(TZ).weekday() for time in asked["times"]} == {5}

    done = ok(pick(riya, asked))
    name = done["place_name"]
    assert done["agreed"] is True
    assert when(done["chosen_start"]) == when(asked["times"][0]["start"])
    assert name in {one["name"] for one in done["cards"]}
    assert ok(pick(riya, asked)) == done

    for client in (om, riya):
        [meeting] = [c for c in cards(client) if c["kind"] == "moment"]
        assert (meeting["state"], meeting["way"]) == ("agreed", "in_person")
        assert (meeting["place"]["kind"], meeting["place"]["words"]) == ("named", name)
        assert meeting["minutes"] == 60
        [places] = [c for c in cards(client) if c["kind"] == "suggestions"]
        assert places["agreed"] is True and places["place_name"] == name
        assert name in {one["name"] for one in places["cards"]}
    [booked] = context.calendars.moments
    assert (booked.place.words, booked.minutes) == (name, 60)


def test_a_bare_time_never_goes_behind_the_places(om, riya, sent, context, say):
    context.allowed.rows.add((RIYA, OM))
    sent()
    [moment] = context.moments.rows.values()
    assert (moment.state, moment.round, moment.place.kind) == ("asking", 1, "open")

    answer = f"/v1/moments/{moment.id}/answer"
    refused = riya.post(answer, json={"start": moment.options[0].isoformat()})
    assert refused.status_code == 422 and "places" in refused.json()["detail"]
    # A typed yes shows the places again, to tap.
    again = say(riya, "yes", person="Omi", intent="something_else").json()[1]["card"]
    assert again["kind"] == "suggestions" and again["state"] == "sent"
    assert context.moments.rows[moment.id].state == "asking"


@both_stores
@pytest.mark.parametrize("how", ["none_of_these", "not_this_kind", "not_now"])
def test_each_no_reaches_the_asker_only_as_no(om, riya, sent, how):
    sent()
    card = hers(riya)
    place = card["cards"][0]["place_id"] if how == "not_this_kind" else None
    body = {"answer": how, "place_id": place}
    done = ok(riya.post(url(card, "refuse"), json=body))
    assert done["agreed"] is False and done["state"] == "answered"
    assert ok(riya.post(url(card, "refuse"), json=body)) == done
    mine = [c for c in cards(om) if c["kind"] == "suggestions"]
    # The card from before, and one that brings the news.
    assert len(mine) == 2 and all(c["agreed"] is False for c in mine)
    assert how not in json.dumps(mine)
    assert not [c for c in cards(om) + cards(riya) if c["kind"] == "moment"]
    assert pick(riya, card).status_code == 422


def test_what_cannot_be_asked_for(om, riya, sent):
    sent()
    card = hers(riya)
    assert pick(riya, card, place_id="nowhere").json()["detail"] == service.GONE
    body = {"answer": "not_this_kind", "place_id": "nowhere"}
    assert riya.post(url(card, "refuse"), json=body).status_code == 422
    body = {"answer": "yes", "place_id": None}
    assert riya.post(url(card, "refuse"), json=body).status_code == 422
    assert om.post(url(card, "send"), json={"cross_out": None}).status_code == 200
    assert pick(om, card).status_code == 404
    assert riya.post(url(card, "send"), json={"cross_out": None}).status_code == 404


def test_crossing_out_something_that_was_not_shown_is_refused(om, made):
    card = made()["card"]
    answer = om.post(url(card, "send"), json={"cross_out": "nowhere"})
    assert answer.status_code == 422


def test_a_set_nobody_answered_runs_out(om, riya, sent, kept):
    sent()
    card = hers(riya)
    for set_id, one in kept.sets.rows.items():
        kept.sets.rows[set_id] = one.closed_at(now())
    assert hers(riya)["state"] == "expired"
    assert pick(riya, card).status_code == 422
    answer = om.post(url(card, "send"), json={"cross_out": None})
    assert answer.json()["detail"] == service.TOO_LATE


def test_the_asker_can_cancel_it_by_telling_their_agent(om, riya, sent, say, yes, context):
    sent()
    card = hers(riya)
    words = "cancel the meeting with Riya"
    asked = say(om, words, intent="something_else", about="cancel", call=1).json()[1]
    assert asked["card"]["kind"] == "cancel"
    yes(om, asked)
    [moment] = context.moments.rows.values()
    assert moment.state == "withdrawn"
    assert pick(riya, card).status_code == 422


def test_when_the_meeting_moves_on_the_cards_follow_it(om, riya, sent, context):
    sent()
    card = hers(riya)
    [moment] = context.moments.rows.values()

    async def cancel():
        await context.moments.withdraw(moment.id)

    om._client.portal.call(cancel)
    for client in (om, riya):
        assert {c["kind"] for c in cards(client)} == {"moment"}
        assert {c["state"] for c in cards(client)} == {"cancelled"}
    refused = pick(riya, card)
    assert refused.status_code == 422 and refused.json()["detail"] == service.GONE
    body = {"answer": "not_now", "place_id": None}
    assert riya.post(url(card, "refuse"), json=body).status_code == 422


def test_none_of_the_times_on_the_old_address_looks_again(om, riya, sent, context):
    sent()
    card = hers(riya)
    [moment] = context.moments.rows.values()
    assert riya.post(f"/v1/moments/{moment.id}/answer", json={"start": None}).status_code == 204
    assert context.moments.rows[moment.id].round == 2
    assert pick(riya, card).status_code == 422
    assert {c["kind"] for c in cards(riya)} == {"moment"}


def test_a_taken_time_leaves_the_choice_open(om, riya, sent, context):
    sent()
    card = hers(riya)

    class Busy(NoCalendars):
        async def free(self, user_id, windows):
            return []

    context.calendars = Busy()
    assert pick(riya, card).status_code == 422
    [moment] = context.moments.rows.values()
    assert (moment.state, moment.place.kind) == ("asking", "open")
    assert hers(riya)["state"] == "sent"


def test_only_times_when_both_are_free_are_offered(om, riya, find, context):
    afternoon = (now().astimezone(TZ) + timedelta(days=1)).replace(
        hour=14, minute=0, second=0, microsecond=0
    )

    class RiyaBusyTillTwo(NoCalendars):
        async def free(self, user_id, windows):
            if user_id != RIYA:
                return windows
            return [replace(w, start=max(w.start, afternoon)) for w in windows if w.end > afternoon]

    context.calendars = RiyaBusyTillTwo()
    plan = find(om)
    card = ok(om.post(f"/v1/chat/messages/{plan['id']}/suggest"))["card"]
    card = ok(om.post(url(card, "send"), json={"cross_out": None}))
    starts = [datetime.fromisoformat(t["start"]) for t in card["times"]]
    # Half an hour to get there is kept once.
    assert min(starts) == afternoon + timedelta(minutes=30)


def test_or_just_call_before_sending(om, riya, made, kept):
    message = made()
    body = {"words": None, "as_call": True}
    done = ok(om.post(f"/v1/chat/messages/{message['id']}/yes", json=body))
    assert (done["card"]["kind"], done["card"]["way"]) == ("plan", "meet")
    assert done["card"]["can_suggest"] is False and cards(riya) == []
    closed = om.post(url(message["card"], "send"), json={"cross_out": None})
    assert closed.status_code == 422 and cards(riya) == []


def test_a_yes_without_that_changes_nothing(om, riya, made):
    message = made()
    body = {"words": "See you?"}
    done = ok(om.post(f"/v1/chat/messages/{message['id']}/yes", json=body))
    assert done["card"]["kind"] == "suggestions" and cards(riya) == []


def test_the_real_list_offers_nothing(om, find, kept):
    kept.places = load()
    plan = find(om)
    assert plan["card"]["can_suggest"] is False
    answer = om.post(f"/v1/chat/messages/{plan['id']}/suggest")
    assert answer.status_code == 422 and answer.json()["detail"] == service.NOT_YET


def test_nothing_to_find_when_a_place_is_named(om, find):
    plan = find(om, "Meet Riya at Blue Tokai tomorrow", where="named", place_said="Blue Tokai")
    assert plan["card"]["can_suggest"] is False
    assert om.post(f"/v1/chat/messages/{plan['id']}/suggest").status_code == 422


def test_only_between_two_who_linked_both_ways(om, find, context):
    context.directory.circles[RIYA] = []
    plan = find(om)
    assert plan["card"]["can_suggest"] is False
    answer = om.post(f"/v1/chat/messages/{plan['id']}/suggest")
    assert answer.json()["detail"] == service.NOT_LINKED


def test_without_a_key_places_and_tastes_are_off(om, find, context):
    context.suggestions = None
    assert find(om)["card"]["can_suggest"] is False
    answer = om.get("/v1/tastes")
    assert answer.status_code == 422 and "off" in answer.json()["detail"]


def test_a_real_server_without_a_key_keeps_no_tastes():
    live = VoiceSettings(_env_file=None, app_env="production")
    assert _suggestions(live, object()) is None


def test_home_says_who_has_the_app_and_linked_back(om, context):
    people = {p["nickname"]: p["has_app"] for p in ok(om.get("/v1/home"))["people"]}
    assert people == {"Dadi": False, "Riya": True, "Nana": False}
    context.directory.circles[RIYA] = []
    people = {p["nickname"]: p["has_app"] for p in ok(om.get("/v1/home"))["people"]}
    assert people[RIYA_FRIEND.nickname] is False


@both_stores
def test_your_own_tastes(om, riya):
    empty = ok(om.get("/v1/tastes"))
    assert empty == {
        "set": False,
        "favourites": [],
        "crossed": None,
        "needs": [],
        "price_ceiling": 3,
        "areas": [],
    }
    areas = ok(om.get("/v1/places/areas"))
    assert {"id": "indiranagar", "name": "Indiranagar"} in areas
    mine = {
        "favourites": ["cafe"],
        "crossed": "film",
        "needs": ["veg"],
        "price_ceiling": 2,
        "areas": ["indiranagar"],
    }
    assert ok(om.put("/v1/tastes", json=mine)) == {"set": True} | mine
    assert ok(om.get("/v1/tastes")) == {"set": True} | mine
    assert ok(riya.get("/v1/tastes")) == empty
    for wrong in ({"areas": ["atlantis"]}, {"crossed": "cafe"}, {"favourites": ["cafe"] * 2}):
        assert om.put("/v1/tastes", json=mine | wrong).status_code == 422


def test_an_answer_is_not_the_same_as_saying_what_you_like(om, riya, sent):
    sent()
    ok(pick(riya, hers(riya)))
    assert ok(riya.get("/v1/tastes"))["set"] is False


def test_nothing_of_riyas_tastes_is_in_what_om_gets(om, riya, find, context, kept, say):
    def everything(riyas: Tastes) -> str:
        kept.places = made_up_places(veg="yes", jain="yes")
        kept.tastes, kept.sets = MemoryTastes(), MemorySets()
        kept.tastes.rows[RIYA] = riyas
        context.chat.rows.clear()
        context.moments.rows.clear()
        plan = find(om)
        card = ok(om.post(f"/v1/chat/messages/{plan['id']}/suggest"))["card"]
        after = ok(om.post(url(card, "send"), json={"cross_out": None}))
        ok(pick(riya, hers(riya)))
        return _plain([card, after, om.get("/v1/chat/messages").json()])

    plain = everything(Tastes())
    with_need = everything(
        Tastes(
            needs=frozenset({"jain"}),
            favourites=("cafe",),
            price_ceiling=1,
            areas=frozenset({"indiranagar"}),
            said=True,
        )
    )
    assert with_need == plain


def _plain(said) -> str:
    """Without what differs from one run to the next: IDs, when it was said, and the shuffle."""

    def tidy(value):
        if isinstance(value, dict):
            drop = ("created_at", "map_url")
            return {k: tidy(v) for k, v in value.items() if k not in drop}
        if isinstance(value, list):
            return sorted((tidy(v) for v in value), key=lambda v: json.dumps(v, sort_keys=True))
        return value

    text = json.dumps(tidy(said), sort_keys=True)
    text = re.sub(r"[0-9a-f]{8}-[0-9a-f-]{27}", "ID", text)
    # Riya picks the first place offered, which the shuffle decides.
    return re.sub(r'"(place_name|words)": "[^"]*(Ghar|Point|Gali)"', '"place": "X"', text)


@pytest.mark.parametrize("words", ["I want to meet Riya", "रिया से मिलना है"])
def test_plan_something_is_read_as_a_meeting(om, say, words):
    """What "Plan something" on the nearby card puts in the box."""
    assert asks_to_meet(words)
    card = say(om, words, where="not_said").json()[1]["card"]
    assert (card["kind"], card["way"], card["place"]["kind"]) == ("plan", "in_person", "open")
