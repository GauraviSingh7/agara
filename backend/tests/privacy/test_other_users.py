"""One person can never read or change what is another's, at any address the app has.

A new address fails `test_every_address_is_checked` until it is added below, so none is forgotten.
"""

from contextlib import contextmanager
from datetime import timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import psycopg
import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.core import auth
from app.core.config import Settings, get_settings
from app.features.actions.service import propose_action
from app.features.board.store import Item
from app.features.calls import queries as calls
from app.features.calls import talks
from app.features.calls.models import CallLog
from app.features.chat.models import ChatMessage, HelpCard
from app.features.memories.models import Fact
from app.features.moments import weekly
from app.features.moments.models import Moment, Window, expiry_of, now
from app.features.nudges.models import Nudge
from app.features.nudges.queries import store as nudges
from app.features.reminders.store import Reminder
from app.features.suggestions.sets import Card, SuggestionSet
from app.features.thoughts.models import Thought
from app.main import create_app
from app.voice.dev import DEMO_RIYA, DEMO_USER
from app.voice.settings import VoiceSettings

from ..test_account import SETUP

OM, RIYA = DEMO_USER, DEMO_RIYA
STRANGER = UUID("00000000-0000-4000-8000-000000000099")
DADI = UUID("00000000-0000-4000-8000-000000000011")
OMS_RIYA = UUID("00000000-0000-4000-8000-000000000013")
# In everything that is Om's. If the stranger ever sees it, something leaked.
SECRET = "mango pickle"

START = "2030-01-01T10:00:00Z"
# Every address with somebody's ID in it, and something to send there.
WITH_AN_ID = {
    "GET /v1/chat/messages/{message_id}": None,
    "POST /v1/chat/messages/{message_id}/person": {"person_id": str(DADI)},
    "POST /v1/chat/messages/{message_id}/yes": {"words": "hi"},
    "POST /v1/chat/messages/{message_id}/dropped": {"choice": "cancel"},
    "POST /v1/chat/messages/{message_id}/talked": {"talked": True},
    "POST /v1/moments/{moment_id}/answer": {"start": None},
    "POST /v1/moments/{moment_id}/decline": None,
    "POST /v1/moments/{moment_id}/later": None,
    "PUT /v1/moments/{moment_id}/allow": None,
    "DELETE /v1/moments/{moment_id}/allow": None,
    "DELETE /v1/moments/{moment_id}/weekly": None,
    "DELETE /v1/memories/{fact_id}": None,
    "PUT /v1/moments/{moment_id}/meet-link": {"url": "https://meet.google.com/abc-defg-hij"},
    "POST /v1/reminders/{reminder_id}/done": None,
    "DELETE /v1/reminders/{reminder_id}": None,
    "POST /v1/reminders/{reminder_id}/back": None,
    "GET /v1/thoughts/{thought_id}": None,
    "PATCH /v1/thoughts/{thought_id}": {"words": "changed"},
    "DELETE /v1/thoughts/{thought_id}": None,
    "POST /v1/thoughts/{thought_id}/words": None,
    "POST /v1/thoughts/{thought_id}/opened": None,
    "POST /v1/thoughts/{thought_id}/link": {"share_phone": False},
    "PATCH /v1/thoughts/{thought_id}/link": {"share_phone": True},
    "DELETE /v1/thoughts/{thought_id}/link": None,
    "GET /v1/actions/{action_id}": None,
    "POST /v1/actions/{action_id}/confirm": None,
    "POST /v1/actions/{action_id}/reject": None,
    "GET /v1/nudges/{nudge_id}": None,
    "POST /v1/chat/messages/{message_id}/suggest": None,
    "POST /v1/suggestions/{set_id}/send": {"cross_out": None},
    "POST /v1/suggestions/{set_id}/pick": {"place_id": "chai-ghar", "start": START},
    "POST /v1/suggestions/{set_id}/refuse": {"answer": "not_now", "place_id": None},
    "GET /v1/nearby/{person_id}": None,
    "PUT /v1/home/free-now/{person_id}": None,
    "DELETE /v1/home/free-now/{person_id}": None,
    "PUT /v1/nearby/{person_id}": {"adult": True},
    "DELETE /v1/nearby/{person_id}": None,
    "POST /v1/nearby/{person_id}/press": {"area": "indiranagar", "until": START},
    "DELETE /v1/nearby/{person_id}/press": None,
    "PUT /v1/people/{added_id}": {"nickname": "changed", "language": "en-IN"},
    "DELETE /v1/people/{added_id}": None,
    "POST /v1/people/{added_id}/invite": None,
    "POST /v1/people/{added_id}/link": {"invite_id": str(uuid4())},
    "DELETE /v1/people/{added_id}/link": None,
    "PUT /v1/board/{item_id}": {"kind": "film", "title": "changed"},
    "DELETE /v1/board/{item_id}": None,
    "PUT /v1/board/{item_id}/me-too": None,
    "DELETE /v1/board/{item_id}/me-too": None,
    "POST /v1/board/{item_id}/watch": {"person_id": str(DADI)},
}
# Deleting what isn't there is fine, so this says yes to anyone, and changes nothing.
SAYS_NOTHING = ["DELETE /v1/memories/{fact_id}"]
# These only ever show the one who asks what is theirs.
THEIR_OWN = [
    "GET /v1/chat/messages",
    "GET /v1/thoughts",
    "GET /v1/reminders",
    "GET /v1/nudges",
    "GET /v1/home",
    "GET /v1/home/free-now",
    "GET /v1/people",
    "GET /v1/links",
    "GET /v1/board",
    "GET /v1/alerts",
    "GET /v1/memories",
    "GET /v1/me",
    "GET /v1/calendar",
    "GET /v1/calls/free-until",
    "GET /v1/tastes",
    "GET /v1/places/areas",
    "GET /v1/calendar/events",
    # The list read from your own Google Contacts, for ten minutes. tests/test_google_contacts.py.
    "GET /v1/contacts",
]
# What some of them cannot be asked without.
ASKED_WITH = {
    "GET /v1/calendar/events": "?start=2026-12-27T00:00:00Z&end=2026-12-28T00:00:00Z",
}
# These add something of their own, or change only their own settings.
FOR_THEMSELVES = [
    "POST /v1/chat/messages",
    "POST /v1/thoughts",
    "POST /v1/reminders",
    "POST /v1/calls",
    "POST /v1/people",
    "POST /v1/board",
    "POST /v1/alerts/read",
    "POST /v1/memories",
    # The invite itself is the key, and is tested in tests/test_links.py.
    "POST /v1/links/look",
    "POST /v1/links/answer",
    "PUT /v1/me",
    "PUT /v1/tastes",
    "PATCH /v1/tastes/area",
    "POST /v1/calendar/connect",
    "DELETE /v1/calendar",
    # Only ever your own list from Google, and the people you tick go to your own circle.
    "POST /v1/contacts/connect",
    "POST /v1/contacts/add",
    "DELETE /v1/contacts",
]
# Open without an account. A guest's link is its own key, and is tested in tests/voice.
PUBLIC = [
    "GET /healthz",
    "GET /v1/login",
    "GET /v1/guest/{token}",
    "POST /v1/guest/{token}/time",
    "POST /v1/guest/{token}/reply",
    "DELETE /v1/guest/{token}/reply",
]


@contextmanager
def running(tmp_path, database_url=None):
    voice = VoiceSettings(
        _env_file=None,
        app_env="development",
        database_url=database_url and SecretStr(database_url),
        local_files_dir=tmp_path,
        guest_page=tmp_path / "guest.html",
    )
    app = create_app(Settings(_env_file=None, app_env="development"), voice)
    with TestClient(app) as client:
        for user in (OM, RIYA, STRANGER):
            answer = client.put("/v1/me", json=SETUP, headers={"X-Demo-User": str(user)})
            assert answer.status_code == 200
        yield client


@pytest.fixture(params=["memory", "postgres"])
def client(request, tmp_path):
    url = None
    if request.param == "postgres":
        url = request.getfixturevalue("database_url")
        with psycopg.connect(url, autocommit=True) as db:
            db.execute("insert into auth.users values (%s)", (STRANGER,))
    with running(tmp_path, url) as client:
        yield client


@pytest.fixture
def ids(client) -> dict[str, UUID]:
    """One of everything, and all of it Om's."""
    ctx = client.app.state.voice
    start = now() + timedelta(days=1)
    thought = Thought(id=uuid4(), owner_id=OM, person_id=DADI, kind="text", words=SECRET)
    message = ChatMessage(owner_id=OM, author="agent", words=SECRET, card=HelpCard(why="no_call"))
    reminder = Reminder(owner_id=OM, what=SECRET, at=start)
    moment = Moment(
        asker_id=OM,
        person_id=DADI,
        other_id=RIYA,
        minutes=20,
        way="meet",
        windows=[Window(start, start + timedelta(hours=1))],
        options=[start],
        expires_at=expiry_of([start]),
    )
    fact = Fact(owner_id=OM, person_id=DADI, kind="note", words=SECRET)
    nudge = Nudge(owner_id=OM, person_id=DADI, person_name=SECRET, reason=SECRET, created_at=now())
    suggested = SuggestionSet(
        id=uuid4(),
        asker_id=OM,
        person_id=OMS_RIYA,
        other_id=RIYA,
        cards=(Card("chai-ghar", SECRET, "cafe", 50, 50, 50),),
        windows=(Window(start, start + timedelta(hours=3)),),
        expires_at=start,
        removed=0,
        engine="1",
        language="en-IN",
    )

    item = Item(OM, "film", SECRET, state="done", rating=4, review=SECRET)

    async def add():
        await ctx.thoughts.add(thought)
        await ctx.chat.add(message)
        await ctx.reminders.save(reminder)
        await ctx.board.add(item)
        await ctx.board.me_too(item.id, RIYA, True)
        await ctx.moments.add(moment)
        await nudges().add(nudge)
        await ctx.memories.save(fact, [])
        await weekly.start(ctx, moment)
        await ctx.suggestions.sets.add(suggested, 3, now())
        await client.app.state.nearby.store.switch_on(OM, RIYA)

    client.portal.call(add)
    person = {"nickname": SECRET, "language": "en-IN"}
    added = client.post("/v1/people", json=person, headers={"X-Demo-User": str(OM)}).json()
    call = calls.put(
        CallLog(owner_id=OM, person_id=DADI, person_name=SECRET, channel="phone", started_at=now())
    )
    return {
        "thought_id": thought.id,
        "message_id": message.id,
        "reminder_id": reminder.id,
        "moment_id": moment.id,
        "nudge_id": nudge.id,
        "set_id": suggested.id,
        # Riya as Om knows her. Nobody else has anyone by this ID.
        "person_id": OMS_RIYA,
        "fact_id": fact.id,
        "item_id": item.id,
        "call_id": call.id,
        "added_id": UUID(added["id"]),
        "action_id": propose_action(OM, "send_thought", {"words": SECRET}, SECRET),
    }


def ask(client, address, ids, user, body=None):
    method, path = address.split(" ")
    headers = {"X-Demo-User": str(user)}
    return client.request(method, path.format(**ids), json=body, headers=headers)


def everything_of_oms(client, ids) -> list:
    ctx = client.app.state.voice

    async def read():
        return [
            await ctx.thoughts.get(OM, ids["thought_id"]),
            await ctx.chat.get(OM, ids["message_id"]),
            await ctx.reminders.get(OM, ids["reminder_id"]),
            await ctx.moments.get(ids["moment_id"]),
            await nudges().get(ids["nudge_id"]),
            await ctx.memories.get(OM, ids["fact_id"]),
            await ctx.weekly.get(OM, DADI),
            await ctx.board.of(OM),
            await ctx.board.said_to(OM),
            await talks.store().last_talked(OM, DADI),
            await ctx.suggestions.sets.get(ids["set_id"]),
            await ctx.suggestions.tastes.get(OM),
            await client.app.state.nearby.store.own(OM, RIYA, now().date()),
            await ctx.directory.person(OM, ids["added_id"]),
        ]

    return [*client.portal.call(read), calls.get(ids["call_id"])]


def test_nothing_of_anothers_can_be_read_or_changed(client, ids):
    before = everything_of_oms(client, ids)
    for address, body in WITH_AN_ID.items():
        answer = ask(client, address, ids, STRANGER, body)
        refused = (204,) if address in SAYS_NOTHING else (403, 404)
        assert answer.status_code in refused, f"{address} answered {answer.status_code}"
        assert SECRET not in answer.text, address
    assert everything_of_oms(client, ids) == before


def test_lists_only_show_your_own(client, ids):
    for address in THEIR_OWN:
        answer = ask(client, address + ASKED_WITH.get(address, ""), ids, STRANGER)
        assert answer.status_code == 200 and SECRET not in answer.text, address
    # Om does see it, so the test would notice.
    assert SECRET in ask(client, "GET /v1/home", ids, OM).text
    assert SECRET in ask(client, "GET /v1/chat/messages", ids, OM).text


def test_nobody_writes_to_someone_in_anothers_circle(client):
    data = {"person_id": str(DADI), "kind": "text", "client_id": str(uuid4()), "words": "hi"}
    answer = client.post("/v1/thoughts", data=data, headers={"X-Demo-User": str(STRANGER)})
    assert answer.status_code == 404


def test_a_call_cannot_settle_anothers_nudge(client, ids):
    call = {"person_id": str(DADI), "channel": "phone", "phone": "+919876543210"}
    before = everything_of_oms(client, ids)
    ask(client, "POST /v1/calls", ids, STRANGER, call | {"nudge_id": str(ids["nudge_id"])})
    assert everything_of_oms(client, ids) == before


def test_every_address_is_checked(client):
    known = [*WITH_AN_ID, *THEIR_OWN, *FOR_THEMSELVES, *PUBLIC]
    found = {
        f"{method.upper()} {path}"
        for path, methods in client.app.openapi()["paths"].items()
        for method in methods
    }
    assert found == set(known), "Add the new address to one of the lists above."


def test_nothing_opens_without_signing_in(tmp_path, monkeypatch):
    """With the real login, as on the public address. The demo header is refused there too."""
    monkeypatch.setenv("SUPABASE_URL", "https://project.supabase.test")
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "public")
    get_settings.cache_clear()
    monkeypatch.setattr(auth, "_keys", lambda _: SimpleNamespace())
    voice = VoiceSettings(_env_file=None, app_env="development", local_files_dir=tmp_path)
    client = TestClient(create_app(get_settings(), voice))
    ids = dict.fromkeys(
        (
            "thought_id",
            "message_id",
            "reminder_id",
            "moment_id",
            "nudge_id",
            "set_id",
            "person_id",
            "call_id",
            "fact_id",
            "action_id",
            "added_id",
            "item_id",
        ),
        uuid4(),
    )
    try:
        for address in [*WITH_AN_ID, *THEIR_OWN, *FOR_THEMSELVES]:
            assert ask(client, address, ids, OM, {}).status_code == 401, address
    finally:
        monkeypatch.undo()
        get_settings.cache_clear()
