"""Adding your own people: who is in your circle, and what your agent then does with them."""

from datetime import timedelta
from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core.config import Settings
from app.core.rhythm import Rhythm
from app.db.pool import make_pool
from app.features.circle.models import Added
from app.features.circle.queries import PostgresPeople
from app.features.memories.models import Fact
from app.features.moments.models import Moment, Window, expiry_of, now
from app.features.reminders.store import Reminder
from app.main import create_app
from app.voice.settings import VoiceSettings

from .test_account import SETUP

ME, OTHER = str(uuid4()), str(uuid4())
MAUSI = {
    "nickname": " Mausi ",
    "language": "hi-IN",
    "gender": "Female",
    "phone": "+91 98765 43210",
    "has_whatsapp": True,
    "rhythm": "fortnightly",
}


def running(tmp_path, database_url=None):
    voice = VoiceSettings(
        _env_file=None,
        app_env="development",
        database_url=database_url and SecretStr(database_url),
        local_files_dir=tmp_path,
        guest_page=tmp_path / "guest.html",
    )
    return TestClient(create_app(Settings(_env_file=None, app_env="development"), voice))


@pytest.fixture
def me(tmp_path):
    with running(tmp_path) as client:
        for user in (ME, OTHER):
            client.put("/v1/me", json=SETUP, headers={"X-Demo-User": user})
        client.headers["X-Demo-User"] = ME
        yield client


def names(client, **headers):
    return [p["nickname"] for p in client.get("/v1/home", **headers).json()["people"]]


def test_someone_new_is_known_everywhere_and_only_to_you(me):
    added = me.post("/v1/people", json=MAUSI)
    assert added.status_code == 201
    expected = MAUSI | {"nickname": "Mausi", "phone": "+919876543210", "id": added.json()["id"]}
    assert added.json() == expected
    assert me.get("/v1/people").json() == [expected]
    assert names(me) == ["Mausi"]
    assert names(me, headers={"X-Demo-User": OTHER}) == []


def test_the_whole_way_to_an_agreed_call(me):
    """What someone does who is alone, with one new account."""
    person_id = me.post("/v1/people", json=MAUSI).json()["id"]
    # Without a Sarvam key the agent asks who, and a tap does the rest.
    asked = me.post(
        "/v1/chat/messages", data={"client_id": str(uuid4()), "words": "Mausi se baat karni hai"}
    ).json()[1]
    assert [p["nickname"] for p in asked["card"]["people"]] == ["Mausi"]
    plan = me.post(f"/v1/chat/messages/{asked['id']}/person", json={"person_id": person_id}).json()
    assert plan["card"]["kind"] == "plan" and plan["card"]["options"]
    sent = me.post(f"/v1/chat/messages/{plan['id']}/yes", json={"words": "Kab baat karein?"})
    assert sent.status_code == 200
    thought_id = sent.json()["card"]["thought_id"]
    link = me.post(f"/v1/thoughts/{thought_id}/link", json={"share_phone": False}).json()
    token = link["url"].rsplit("/", 1)[1]
    guest = me.get(f"/v1/guest/{token}").json()
    start = guest["moment"]["options"][0]
    assert me.post(f"/v1/guest/{token}/time", json={"start": start}).status_code == 200
    assert me.get("/v1/home").json()["next_call"]["nickname"] == "Mausi"


@pytest.mark.parametrize(
    "changes",
    [
        {"nickname": "  "},
        {"nickname": "12"},
        {"nickname": "a" * 41},
        {"language": "fr-FR"},
        {"phone": "98765"},
        {"rhythm": "hourly"},
        {"gender": "Robot"},
    ],
)
def test_wrong_details_are_refused(me, changes):
    assert me.post("/v1/people", json=MAUSI | changes).status_code == 422
    assert me.get("/v1/people").json() == []


@pytest.mark.parametrize("name", ["mausi", "Mausi ji", "मौसी"])
def test_two_people_who_sound_the_same_are_refused(me, name):
    me.post("/v1/people", json=MAUSI)
    again = me.post("/v1/people", json=MAUSI | {"nickname": name})
    assert again.status_code == 422 and "Mausi" in again.json()["detail"]


def test_details_can_be_changed(me):
    person_id = me.post("/v1/people", json=MAUSI).json()["id"]
    basic = MAUSI | {"nickname": "Rekha mausi", "has_whatsapp": False, "phone": None}
    assert me.put(f"/v1/people/{person_id}", json=basic).status_code == 200
    # Keeping the same name is not a clash with themselves.
    assert me.put(f"/v1/people/{person_id}", json=basic).status_code == 200
    assert names(me) == ["Rekha mausi"]
    assert me.put(f"/v1/people/{uuid4()}", json=MAUSI).status_code == 404


def test_removing_someone_takes_what_is_kept_about_them(me):
    person_id = me.post("/v1/people", json=MAUSI).json()["id"]
    ctx, owner, person = me.app.state.voice, UUID(ME), UUID(person_id)

    async def keep():
        await ctx.memories.save(
            Fact(owner_id=owner, person_id=person, kind="note", words="likes tea"), []
        )
        await ctx.reminders.save(
            Reminder(owner_id=owner, what="Call Mausi", at=now(), person_id=person)
        )

    me.portal.call(keep)
    assert me.delete(f"/v1/people/{person_id}").status_code == 204
    assert names(me) == []
    assert me.portal.call(ctx.memories.about, owner) == []
    assert me.portal.call(ctx.reminders.open, owner) == []
    assert me.delete(f"/v1/people/{person_id}").status_code == 404


def test_someone_with_a_call_is_not_removed(me):
    person_id = me.post("/v1/people", json=MAUSI).json()["id"]
    start = now() + timedelta(days=1)
    moment = Moment(
        asker_id=UUID(ME), person_id=UUID(person_id), other_id=None, minutes=20, way="phone",
        windows=[Window(start, start + timedelta(hours=1))], options=[start],
        expires_at=expiry_of([start]), state="agreed", chosen_start=start,
    )  # fmt: skip
    me.portal.call(me.app.state.voice.moments.add, moment)
    refused = me.delete(f"/v1/people/{person_id}")
    assert refused.status_code == 422 and "Cancel it first" in refused.json()["detail"]
    assert names(me) == ["Mausi"]


def test_they_are_still_there_after_a_restart(database_url, tmp_path):
    with running(tmp_path, database_url) as client:
        client.headers["X-Demo-User"] = ME
        client.put("/v1/me", json=SETUP)
        client.post("/v1/people", json=MAUSI)
    with running(tmp_path, database_url) as client:
        client.headers["X-Demo-User"] = ME
        assert names(client) == ["Mausi"]


async def test_people_in_postgres(database_url):
    om, riya = UUID(int=1), UUID(int=2)
    with psycopg.connect(database_url, autocommit=True) as db:
        db.execute("insert into auth.users values (%s), (%s)", (om, riya))

    def added(owner, name, **more):
        values = {"language": "hi-IN", "gender": None, "phone": None, "has_whatsapp": True}
        return Added(owner_id=owner, nickname=name, rhythm=Rhythm.weekly, **values | more)

    dadi = added(om, "Dadi")
    async with make_pool(database_url) as pool:
        store = PostgresPeople(pool)
        await store.save(dadi)
        assert await store.all(om) == [dadi]
        assert (await store.get(om, dadi.id)).rhythm is Rhythm.weekly
        assert await store.get(riya, dadi.id) is None
        # Nobody can take over somebody else's person.
        await store.save(added(riya, "Mine now", id=dadi.id))
        await store.delete(riya, dadi.id)
        assert await store.all(om) == [dadi]
        await store.delete(om, dadi.id)
        assert await store.all(om) == []
        await store.save(dadi)

    with psycopg.connect(database_url) as db:
        db.execute("select set_config('request.jwt.claims', %s, true)", (f'{{"sub": "{riya}"}}',))
        db.execute("set local role authenticated")
        assert db.execute("select nickname from people").fetchall() == []
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute("delete from people")
