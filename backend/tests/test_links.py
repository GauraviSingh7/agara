"""Linking two accounts: an invite that works once, an answer that links them, and taking it all
apart."""

import asyncio
from dataclasses import replace
from datetime import timedelta
from urllib.parse import unquote
from uuid import UUID, uuid4

import psycopg
import pytest

from app.core.rhythm import Rhythm
from app.db.pool import make_pool
from app.features.circle import links as linking
from app.features.circle.links_store import Invite, PostgresLinks
from app.features.circle.models import Added
from app.features.circle.queries import PostgresPeople
from app.features.moments import weekly
from app.features.moments.models import Moment, Window, expiry_of, now

from .test_account import SETUP
from .test_people import MAUSI, running

ASHA, BINA, CARA = (uuid4() for _ in range(3))
NAMES = {ASHA: "Asha", BINA: "Bina", CARA: "Cara"}


class As:
    """One account, asking by itself."""

    def __init__(self, client, user_id):
        self.client, self.id = client, user_id

    def __call__(self, method, path, body=None):
        headers = {"X-Demo-User": str(self.id)}
        return self.client.request(method, f"/v1{path}", json=body, headers=headers)

    def add(self, nickname, **more):
        return self("POST", "/people", MAUSI | {"nickname": nickname} | more).json()["id"]

    def invite(self, person_id):
        made = self("POST", f"/people/{person_id}/invite")
        assert made.status_code == 200, made.text
        return made.json()["url"].split("#")[1]

    def answer(self, token, **who):
        return self("POST", "/links/answer", {"token": token, **who})

    def states(self):
        return {row["nickname"]: row["state"] for row in self("GET", "/links").json()}

    def confirm(self, person_id):
        waiting = [r for r in self("GET", "/links").json() if r["person_id"] == person_id]
        return self("POST", f"/people/{person_id}/link", {"invite_id": waiting[0]["invite_id"]})


@pytest.fixture(params=["memory", "postgres"])
def client(request, tmp_path):
    url = None
    if request.param == "postgres":
        url = request.getfixturevalue("database_url")
        with psycopg.connect(url, autocommit=True) as db:
            for user in NAMES:
                db.execute("insert into auth.users values (%s)", (user,))
    with running(tmp_path, url) as client:
        for user, name in NAMES.items():
            headers = {"X-Demo-User": str(user)}
            assert client.put("/v1/me", json=SETUP | {"name": name}, headers=headers).is_success
        yield client


@pytest.fixture
def asha(client):
    return As(client, ASHA)


@pytest.fixture
def bina(client):
    return As(client, BINA)


@pytest.fixture
def cara(client):
    return As(client, CARA)


@pytest.fixture
def linked(asha, bina):
    """Asha and Bina, linked. Each one's ID for the other."""
    hers = asha.add("Bina di")
    assert bina.answer(asha.invite(hers), nickname="Asha").status_code == 204
    return hers, bina("GET", "/people").json()[0]["id"]


def person(client, owner, person_id):
    return client.portal.call(client.app.state.voice.directory.person, owner, UUID(person_id))


def test_the_whole_way(client, asha, bina):
    hers = asha.add("Bina di")
    assert asha.states() == {}
    token = asha.invite(hers)
    assert asha.states() == {"Bina di": "invited"}
    assert bina("POST", "/links/look", {"token": token}).json() == {"name": "Asha"}
    assert bina.answer(token).status_code == 204

    # Sending the invite was Asha's yes, so Bina's answer links them both.
    theirs = bina("GET", "/people").json()[0]["id"]
    assert asha.states() == {"Bina di": "linked"} and bina.states() == {"Asha": "linked"}
    assert person(client, ASHA, hers).user_id == BINA
    assert person(client, BINA, theirs).user_id == ASHA
    assert asha("GET", "/home").json()["people"][-1]["has_app"] is True
    # Asha hears of it from the bell (tests/test_alerts.py), and Bina, who did it, hears nothing.
    assert asha("GET", "/alerts").json()["unread"] == 1
    assert bina("GET", "/alerts").json()["unread"] == 0


def test_a_request_goes_to_the_others_own_chat(client, asha, bina, linked):
    hers, _ = linked
    form = {"client_id": str(uuid4()), "words": "Bina di se baat karni hai"}
    headers = {"X-Demo-User": str(ASHA)}
    asked = client.post("/v1/chat/messages", data=form, headers=headers).json()[1]
    path = f"/chat/messages/{asked['id']}"
    plan = asha("POST", f"{path}/person", {"person_id": hers}).json()
    assert plan["card"]["has_app"] is True
    assert asha("POST", f"/chat/messages/{plan['id']}/yes", {"words": "Baat karein?"}).is_success

    card = bina("GET", "/chat/messages").json()[-1]["card"]
    assert (card["kind"], card["nickname"], card["state"]) == ("moment", "Asha", "asking")
    start = card["options"][0]
    assert bina("POST", f"/moments/{card['moment_id']}/answer", {"start": start}).is_success
    assert asha("GET", "/home").json()["next_call"]["nickname"] == "Bina di"
    assert bina("GET", "/home").json()["next_call"]["nickname"] == "Asha"


def test_the_invite_never_reaches_a_log_or_the_database(client, asha):
    hers = asha.add("Bina di")
    made = asha("POST", f"/people/{hers}/invite").json()
    token = made["url"].split("#")[1]
    assert made["url"].endswith(f"/link#{token}") and len(token) >= 43
    assert made["whatsapp_url"].startswith("https://wa.me/919876543210?text=")
    [kept] = client.portal.call(client.app.state.links.of, ASHA)
    assert token not in repr(kept)


def test_an_invite_to_someone_who_reads_bengali_is_in_bengali(asha):
    hers = asha.add("Bina di", language="bn-IN")
    made = asha("POST", f"/people/{hers}/invite").json()
    text = unquote(made["whatsapp_url"].split("text=")[1])
    assert text.startswith("Bina di, Asha Agara-য় আপনাকে যুক্ত হওয়ার আমন্ত্রণ জানিয়েছেন।")
    assert text.endswith(made["url"])


def test_an_existing_person_can_be_chosen(asha, bina):
    mine = bina.add("Asha didi")
    assert bina.answer(asha.invite(asha.add("Bina di")), person_id=mine).status_code == 204
    assert bina.states() == {"Asha didi": "linked"}
    assert len(bina("GET", "/people").json()) == 1


def test_an_invite_works_once(asha, bina, cara):
    token = asha.invite(asha.add("Bina di"))
    assert bina.answer(token).status_code == 204
    for path in ("look", "answer"):
        assert cara("POST", f"/links/{path}", {"token": token}).status_code == 404
    # Whoever was too late has nobody new in their circle.
    assert cara("GET", "/people").json() == []
    assert bina.answer(token).status_code == 404


def test_the_wrong_person_can_be_unlinked(client, asha, bina, cara):
    hers = asha.add("Bina di")
    token = asha.invite(hers)
    cara.answer(token)
    assert person(client, ASHA, hers).user_id == CARA
    assert asha("DELETE", f"/people/{hers}/link").status_code == 204
    assert asha.states() == {} and cara.states() == {}
    assert person(client, ASHA, hers).user_id is None
    # The same link is no use to anyone after that.
    assert bina.answer(token).status_code == 404


def answered_earlier(client, owner, person_id, by):
    """An invite answered before answering linked by itself, still waiting for a yes."""
    theirs = As(client, by).add(NAMES[owner])
    made = Invite(owner, UUID(person_id), "hash", now() + timedelta(days=1), by, UUID(theirs))
    client.portal.call(client.app.state.links.invite, made)
    return theirs


def test_an_answer_from_before_can_still_be_confirmed(client, asha, bina):
    hers = asha.add("Bina di")
    answered_earlier(client, ASHA, hers, BINA)
    assert asha.states() == {"Bina di": "answered"} and bina.states() == {"Asha": "waiting"}
    assert asha.confirm(hers).status_code == 204
    assert asha.states() == {"Bina di": "linked"} and bina.states() == {"Asha": "linked"}


def test_only_the_answer_that_was_seen_is_confirmed(client, asha, bina, cara):
    hers = asha.add("Bina di")
    answered_earlier(client, ASHA, hers, BINA)
    seen = asha("GET", "/links").json()[0]["invite_id"]
    # In another tab, a new invite was made, and somebody else answered it.
    answered_earlier(client, ASHA, hers, CARA)
    assert asha("POST", f"/people/{hers}/link", {"invite_id": seen}).status_code == 422
    assert "linked" not in [*asha.states().values(), *cara.states().values()]


def test_the_one_who_answered_cannot_confirm_it(client, asha, bina):
    hers = asha.add("Bina di")
    theirs = answered_earlier(client, ASHA, hers, BINA)
    invite_id = asha("GET", "/links").json()[0]["invite_id"]
    for person_id, status in ((hers, 404), (theirs, 422)):
        tried = bina("POST", f"/people/{person_id}/link", {"invite_id": invite_id})
        assert tried.status_code == status
    assert person(client, BINA, theirs).user_id is None


def test_a_new_invite_replaces_the_last(asha, bina):
    hers = asha.add("Bina di")
    old, new = asha.invite(hers), asha.invite(hers)
    assert bina.answer(old).status_code == 404
    assert bina.answer(new).status_code == 204


def test_an_invite_ends(asha, bina, monkeypatch):
    monkeypatch.setattr(linking, "VALID_FOR", timedelta(seconds=-1))
    token = asha.invite(asha.add("Bina di"))
    assert bina("POST", "/links/look", {"token": token}).status_code == 410
    assert bina.answer(token).status_code == 410
    assert asha.states() == {} and bina("GET", "/people").json() == []


def test_what_is_refused(asha, bina, linked):
    hers, theirs = linked
    own = asha.invite(asha.add("Cara"))
    assert "your own invite" in asha("POST", "/links/look", {"token": own}).json()["detail"]
    # The two are linked, so neither a second person nor the same one can be linked again.
    assert "linked already" in bina("POST", "/links/look", {"token": own}).json()["detail"]
    assert asha("POST", f"/people/{hers}/invite").status_code == 422
    assert bina("POST", "/links/look", {"token": "made-up"}).status_code == 404


def test_someone_elses_person_cannot_be_named(asha, bina, cara):
    token = asha.invite(asha.add("Bina di"))
    assert bina.answer(token, person_id=cara.add("Asha")).status_code == 404
    assert asha.states() == {"Bina di": "invited"}


def test_each_can_invite_the_other(asha, bina):
    hers, theirs = asha.add("Bina di"), bina.add("Asha")
    one, two = asha.invite(hers), bina.invite(theirs)
    assert bina.answer(one, person_id=theirs).status_code == 204
    # The first answer links them, and that settles both invites.
    assert asha.answer(two, person_id=hers).status_code == 404
    assert asha.states() == {"Bina di": "linked"} and bina.states() == {"Asha": "linked"}


def between(asker, person_id, other, hours, **more):
    start = now() + timedelta(hours=hours)
    values = {
        "asker_id": asker, "person_id": UUID(person_id), "other_id": other, "minutes": 20,
        "way": "phone", "windows": [Window(start, start + timedelta(hours=1))],
        "options": [start], "expires_at": expiry_of([start]),
    }  # fmt: skip
    return Moment(**values | more)


@pytest.mark.parametrize("who", ["the one who invited", "the one who answered"])
def test_unlinking_ends_everything_between_them(client, asha, bina, linked, who):
    hers, theirs = linked
    ctx, nearby = client.app.state.voice, client.app.state.nearby.store
    agreed = between(ASHA, hers, BINA, 24, state="agreed")
    agreed = replace(agreed, chosen_start=agreed.options[0])
    asked = between(BINA, theirs, ASHA, 48)
    declined = between(ASHA, hers, BINA, 72, state="closed")
    talked = between(ASHA, hers, BINA, -48, state="agreed")
    talked = replace(talked, chosen_start=talked.options[0])
    with_cara = between(ASHA, hers, CARA, 24)
    everything = [agreed, asked, declined, talked, with_cara]

    async def add():
        for moment in everything:
            await ctx.moments.add(moment)
        await weekly.start(ctx, agreed)
        for one, other in ((ASHA, BINA), (BINA, ASHA)):
            await ctx.allowed.add(one, other)
            await nearby.switch_on(one, other)
            await ctx.offers.share(one, other, now(), now() + timedelta(minutes=30))

    client.portal.call(add)
    user, person_id = (asha, hers) if who == "the one who invited" else (bina, theirs)
    assert user("DELETE", f"/people/{person_id}/link").status_code == 204

    async def left():
        return (
            [(await ctx.moments.get(m.id)).state for m in everything],
            await ctx.weekly.everyone(),
            [await ctx.allowed.has(*pair) for pair in ((ASHA, BINA), (BINA, ASHA))],
            [(await nearby.own(*p, now().date()))[0] for p in ((ASHA, BINA), (BINA, ASHA))],
            [await ctx.offers.mine(user, now()) for user in (ASHA, BINA)],
        )

    states, repeats, allowed, on, offers = client.portal.call(left)
    # What is over stays as it was, and so does what is with somebody else.
    assert states == ["withdrawn", "withdrawn", "withdrawn", "agreed", "asking"]
    assert repeats == [] and allowed == on == [False, False]
    assert offers == [{}, {}]
    assert asha.states() == bina.states() == {}
    assert person(client, ASHA, hers).user_id is None
    assert person(client, BINA, theirs).user_id is None
    # Both hear of the two that were ahead, and nothing of the older ones.
    for one in (asha, bina):
        cards = [m["card"] for m in one("GET", "/chat/messages").json() if m["card"]]
        assert [card.get("state") for card in cards if card["kind"] != "linked"] == [
            "cancelled",
            "cancelled",
        ]
    # Undoing it again changes nothing, and they can be linked once more.
    assert user("DELETE", f"/people/{person_id}/link").status_code == 204
    assert bina.answer(asha.invite(hers), person_id=theirs).status_code == 204
    assert asha.states() == {"Bina di": "linked"}


def test_changing_someone_keeps_the_link(client, asha, linked):
    hers, _ = linked
    assert asha("PUT", f"/people/{hers}", MAUSI | {"nickname": "Bina ji"}).is_success
    assert person(client, ASHA, hers).user_id == BINA


def test_removing_someone_unlinks_them_first(client, asha, bina, linked):
    hers, theirs = linked
    asked = between(BINA, theirs, ASHA, 48)
    client.portal.call(client.app.state.voice.moments.add, asked)
    assert asha("DELETE", f"/people/{hers}").status_code == 204
    assert person(client, BINA, theirs).user_id is None and bina.states() == {}
    assert client.portal.call(client.app.state.voice.moments.get, asked.id).state == "withdrawn"


def test_a_call_stops_someone_from_being_removed_and_unlinked(client, asha, linked):
    hers, _ = linked
    agreed = between(ASHA, hers, BINA, 24, state="agreed")
    agreed = replace(agreed, chosen_start=agreed.options[0])
    client.portal.call(client.app.state.voice.moments.add, agreed)
    assert asha("DELETE", f"/people/{hers}").status_code == 422
    assert asha.states() == {"Bina di": "linked"}


def test_removing_who_you_answered_for_takes_the_answer_back(asha, bina):
    hers = asha.add("Bina di")
    bina.answer(asha.invite(hers))
    theirs = bina("GET", "/people").json()[0]["id"]
    assert bina("DELETE", f"/people/{theirs}").status_code == 204
    assert asha.states() == {}


def test_an_answer_that_cannot_link_leaves_nothing_behind(client, asha, bina, monkeypatch):
    hers = asha.add("Bina di")
    token = asha.invite(hers)

    async def cannot(*_):
        return None

    # Such as when something linked one of the two a moment before.
    monkeypatch.setattr(client.app.state.links, "link", cannot)
    assert bina.answer(token).status_code == 422
    assert bina("GET", "/people").json() == [] and bina.states() == {}
    assert person(client, ASHA, hers).user_id is None


async def test_at_the_same_moment_only_one_answers(database_url):
    with psycopg.connect(database_url, autocommit=True) as db:
        for user in NAMES:
            db.execute("insert into auth.users values (%s)", (user,))

    def added(owner, name):
        return Added(owner, name, "en-IN", None, None, True, Rhythm.weekly)

    bina_, asha_, asha_too = added(ASHA, "Bina"), added(BINA, "Asha"), added(CARA, "Asha")
    async with make_pool(database_url) as pool:
        people, links = PostgresPeople(pool), PostgresLinks(pool)
        for one in (bina_, asha_, asha_too):
            await people.save(one)
        made = Invite(ASHA, bina_.id, "hash", now() + timedelta(days=1))
        await links.invite(made)
        first = await asyncio.gather(
            links.answer(made.id, BINA, asha_.id), links.answer(made.id, CARA, asha_too.id)
        )
        assert sorted(first) == [False, True]
        # Two taps on "Yes" link them once.
        both = await asyncio.gather(*(links.link(ASHA, bina_.id, made.id) for _ in range(2)))
        assert sum(sides is not None for sides in both) == 1

    with psycopg.connect(database_url) as db:
        db.execute("select set_config('request.jwt.claims', %s, true)", (f'{{"sub": "{ASHA}"}}',))
        db.execute("set local role authenticated")
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute("select * from people_invites")
