"""Signing in, setting up an agent, and what works before that."""

from contextlib import nullcontext
from dataclasses import replace
from datetime import UTC, datetime, time, timedelta
from types import SimpleNamespace
from uuid import UUID, uuid4

import jwt
import psycopg
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi.testclient import TestClient

from app.agent.times import When, quiet_windows
from app.agent.understand import Request
from app.core import auth
from app.core.config import Settings, get_settings
from app.db.pool import make_pool
from app.features.auth.models import Account
from app.features.auth.queries import PostgresAccounts
from app.features.chat import service as chat
from app.features.moments.models import Window
from app.main import create_app
from app.voice.settings import VoiceSettings

from .conftest import TZ

SUPABASE = "https://project.supabase.test"
KEY, OTHER_KEY = ec.generate_private_key(ec.SECP256R1()), ec.generate_private_key(ec.SECP256R1())
OM = "00000000-0000-4000-8000-000000000001"

SETUP = {
    "name": " Om ",
    "agent_name": "Mitra",
    "language": "hi-IN",
    "phone": "+91 98765 43210",
    "time_zone": "Asia/Kolkata",
    "quiet_from": "21:00",
    "quiet_until": "09:00",
    "agrees_to_sarvam": True,
}


@pytest.fixture
def make(tmp_path):
    (tmp_path / "index.html").write_text("the web app")

    def build(**changes):
        voice = VoiceSettings(
            app_env="development", local_files_dir=tmp_path, guest_page=tmp_path / "guest.html"
        )
        return TestClient(create_app(Settings(app_env="development", **changes), voice))

    return build


@pytest.fixture
def demo(make):
    client = make()
    client.headers["X-Demo-User"] = OM
    return client


@pytest.fixture
def real(make, monkeypatch):
    """The app with Supabase login, where Supabase's public key is ours."""
    monkeypatch.setenv("SUPABASE_URL", SUPABASE)
    monkeypatch.setenv("SUPABASE_PUBLISHABLE_KEY", "public")
    get_settings.cache_clear()
    keys = SimpleNamespace(
        get_signing_key_from_jwt=lambda _: SimpleNamespace(key=KEY.public_key())
    )
    monkeypatch.setattr(auth, "_keys", lambda _: keys)
    yield make()
    monkeypatch.undo()
    get_settings.cache_clear()


def token(key=KEY, algorithm="ES256", **changes):
    claims = {
        "sub": str(uuid4()),
        "aud": "authenticated",
        "iss": f"{SUPABASE}/auth/v1",
        "exp": datetime.now(UTC) + timedelta(hours=1),
        "user_metadata": {"full_name": "Om K"},
        **changes,
    }
    claims = {name: value for name, value in claims.items() if value is not None}
    return {"Authorization": f"Bearer {jwt.encode(claims, key, algorithm)}"}


def test_a_google_login_is_read(real):
    user = str(uuid4())
    me = real.get("/v1/me", headers=token(sub=user))
    assert me.json() == {"user_id": user, "suggested_name": "Om K", "account": None}


@pytest.mark.parametrize(
    "headers",
    [
        {},
        {"X-Demo-User": OM},
        {"Authorization": "Bearer nonsense"},
        token(key=OTHER_KEY),
        token(key="a shared secret that is long enough", algorithm="HS256"),
        token(exp=datetime.now(UTC) - timedelta(minutes=1)),
        token(exp=None),
        token(aud="anon"),
        token(iss="https://other.supabase.test/auth/v1"),
        token(sub="not-a-uuid"),
    ],
    ids=["none", "demo", "junk", "forged", "hs256", "old", "endless", "aud", "iss", "sub"],
)
def test_other_logins_are_refused(real, headers):
    for path in ("/v1/me", "/v1/chat/messages", "/v1/nudges"):
        assert real.get(path, headers=headers).status_code == 401


def test_supabase_being_down_does_not_sign_anyone_out(real, monkeypatch):
    def fail(_):
        raise jwt.PyJWKClientConnectionError("down")

    monkeypatch.setattr(auth, "_keys", lambda _: SimpleNamespace(get_signing_key_from_jwt=fail))
    assert real.get("/v1/me", headers=token()).status_code == 503


def test_real_accounts_start_without_the_made_up_people(real):
    headers = token(sub=OM)
    assert real.put("/v1/me", json=SETUP, headers=headers).status_code == 200
    assert real.get("/v1/home", headers=headers).json()["people"] == []


def test_login_never_shows_the_service_key(make, monkeypatch):
    monkeypatch.setenv("SUPABASE_SERVICE_KEY", "secret")
    get_settings.cache_clear()
    answer = make().get("/v1/login")
    get_settings.cache_clear()
    assert answer.json() == {
        "is_demo": True,
        "is_visitor_demo": False,
        "has_visitor_demo": False,
        "supabase_url": "",
        "supabase_key": "",
    }


def test_the_app_refuses_to_start_without_a_login(tmp_path):
    with pytest.raises(RuntimeError, match="SUPABASE_URL"):
        create_app(Settings(app_env="production"), VoiceSettings(app_env="production"))


@pytest.mark.parametrize(
    "address, is_public",
    [
        ("https://agara.example", True),
        ("http://8.8.8.8", True),
        ("http://localhost:8000", False),
        ("http://192.168.1.20:8000", False),  # a phone on the same Wi-Fi
    ],
)
def test_the_demo_login_never_runs_on_a_public_address(make, address, is_public):
    with pytest.raises(RuntimeError, match="demo login") if is_public else nullcontext():
        make(public_url=address)


def test_a_public_app_needs_https_and_hides_its_list_of_addresses(tmp_path):
    def build(address):
        login = {"supabase_url": SUPABASE, "supabase_publishable_key": "public"}
        settings = Settings(_env_file=None, app_env="production", public_url=address, **login)
        voice = VoiceSettings(
            _env_file=None,
            app_env="production",
            database_url="postgresql://localhost:1/agara",
            supabase_url=SUPABASE,
            supabase_service_key="secret",
            guest_page=tmp_path / "guest.html",
        )
        return create_app(settings, voice)

    with pytest.raises(RuntimeError, match="PUBLIC_URL"):
        build("http://localhost:8000")
    client = TestClient(build("https://agara.example"))  # not started, so nothing connects
    assert client.get("/healthz").status_code == 200
    for path in ("/docs", "/redoc", "/openapi.json"):
        assert client.get(path).status_code == 404


def test_nothing_works_until_the_agent_is_set_up(demo):
    assert demo.get("/v1/chat/messages").status_code == 403
    saved = demo.put("/v1/me", json=SETUP)
    assert saved.json()["account"] == {
        "name": "Om",
        "agent_name": "Mitra",
        "language": "hi-IN",
        "gender": None,
        "phone": "+919876543210",
        "time_zone": "Asia/Kolkata",
        "quiet_from": "21:00:00",
        "quiet_until": "09:00:00",
    }
    assert demo.get("/v1/me").json() == saved.json()
    assert demo.get("/v1/chat/messages").status_code == 200


@pytest.mark.parametrize(
    "changes",
    [
        {"agrees_to_sarvam": False},
        {"name": "  "},
        {"agent_name": "a" * 25},
        {"language": "fr-FR"},
        {"time_zone": "../etc"},
        {"phone": "12"},
        {"gender": "Robot"},
        {"quiet_from": "25:00"},
    ],
)
def test_a_wrong_setup_is_refused(demo, changes):
    assert demo.put("/v1/me", json=SETUP | changes).status_code == 422
    assert demo.get("/v1/me").json()["account"] is None


def test_unknown_addresses_are_not_web_pages(demo):
    assert demo.get("/settings", headers={"Accept": "text/html"}).text == "the web app"
    assert demo.get("/healthz").json() == {"status": "ok"}
    assert demo.get("/v1/nothing", headers={"Accept": "text/html"}).status_code == 404


def at(day, hour):
    return datetime(2026, 12, day, hour, tzinfo=TZ)


def test_quiet_hours_may_pass_midnight():
    day = [Window(at(26, 0), at(26, 23))]
    assert quiet_windows(day, (time(21), time(9)), TZ) == [
        Window(at(25, 21), at(26, 9)),
        Window(at(26, 21), at(27, 9)),
    ]
    assert Window(at(26, 13), at(26, 15)) in quiet_windows(day, (time(13), time(15)), TZ)
    assert quiet_windows(day, (time(8), time(8)), TZ) == []


async def test_accounts_in_postgres(database_url):
    def account(user_id, **changes):
        values = dict(
            user_id=user_id, name="Om", agent_name="Mitra", language="en-IN", gender=None,
            phone=None, time_zone="Asia/Kolkata", quiet_from=time(22), quiet_until=time(8),
            sarvam_agreed_at=datetime(2026, 12, 25, tzinfo=UTC),
        )
        return Account(**values | changes)

    om, riya = UUID(int=1), UUID(int=2)
    async with make_pool(database_url) as pool:
        store = PostgresAccounts(pool, adds_users=True)
        assert await store.get(om) is None
        assert await store.save(account(om)) == account(om)
        await store.save(account(riya, name="Riya"))
        later = datetime(2027, 1, 1, tzinfo=UTC)
        changed = await store.save(account(om, agent_name="Dost", sarvam_agreed_at=later))
        assert changed == account(om, agent_name="Dost")
        assert await store.get(om) == changed

    with psycopg.connect(database_url) as db:
        db.execute("select set_config('request.jwt.claims', %s, true)", (f'{{"sub": "{om}"}}',))
        db.execute("set local role authenticated")
        assert db.execute("select name from profiles").fetchall() == [("Om",)]
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            db.execute("update profiles set name = 'x'")


async def test_the_agent_keeps_to_quiet_hours_unless_asked(context):
    person = await context.directory.person(UUID(int=1), UUID(int=11))
    profile = await context.directory.profile(UUID(int=1))
    context.directory.profiles = {
        UUID(int=1): replace(profile, quiet_hours=(time(17), time(9)))
    }

    async def offered(**when):
        request = Request(intent="find_moment", when=When(day="tomorrow", **when))
        times, _ = await chat._times(context, UUID(int=1), person, request)
        return [start.astimezone(TZ).time() for start in times]

    assert await offered(part="evening") == []
    whole_day = await offered()
    assert whole_day and all(time(9) <= start < time(17) for start in whole_day)
    assert await offered(at=time(19)) == [time(19)]
