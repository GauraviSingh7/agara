"""/demo: anyone can try the app with made-up people, and nothing of it touches the real one."""

from datetime import datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.features.calls import talks
from app.features.moments.models import now
from app.main import create_app
from app.voice.settings import VoiceSettings


@pytest.fixture
def app(tmp_path):
    settings = Settings(_env_file=None, app_env="development", public_demo=True)
    voice = VoiceSettings(_env_file=None, app_env="development", local_files_dir=tmp_path)
    return create_app(settings, voice)


@pytest.fixture
def web(app):
    with TestClient(app) as client:
        yield client


@pytest.fixture
def visit(web):
    """Starts a visit. Gives a way to ask as each of its people."""

    def start():
        people = web.post("/demo/v1/visit").json()["people"]

        def ask(name, method, path, **sent):
            [user_id] = [person["id"] for person in people if person["name"] == name]
            headers = {"X-Demo-User": user_id}
            return web.request(method, f"/demo/v1{path}", headers=headers, **sent)

        return ask

    return start


def test_a_visitor_is_set_up_with_friends_a_board_and_a_chat(visit):
    ask = visit()
    assert ask("Aarav", "GET", "/me").json()["account"]["agent_name"] == "Mitra"
    home = ask("Aarav", "GET", "/home").json()
    has_app = {person["nickname"]: person["has_app"] for person in home["people"]}
    linked = {"Riya", "Kabir", "Meera"}
    assert has_app == {"Dadi": False, "Nana": False} | dict.fromkeys(linked, True)
    assert home["next_call"]["nickname"] in ("Riya", "Kabir")
    assert len(home["reminders"]) == 5
    board = ask("Aarav", "GET", "/board").json()
    assert {item["nickname"] for item in board["shared"]} == linked
    assert any(item["me_too"] for item in board["items"])
    # What each friend put on their board, and Kabir's yes to the coffee.
    alerts = ask("Aarav", "GET", "/alerts").json()
    assert alerts["unread"] == 4
    bell = [(item["kind"], item["nickname"]) for item in alerts["items"]]
    assert sorted(bell) == [("agreed", "Kabir"), *(("board", name) for name in sorted(linked))]
    assert len(ask("Aarav", "GET", "/chat/messages").json()) >= 5
    assert len(ask("Aarav", "GET", "/memories").json()) == 5


def test_the_week_is_filled_and_holds_the_agreed_call(visit):
    ask = visit()
    assert ask("Aarav", "GET", "/calendar").json()["is_connected"] is True
    span = {"start": now().isoformat(), "end": (now() + timedelta(days=7)).isoformat()}
    titles = {e["title"] for e in ask("Aarav", "GET", "/calendar/events", params=span).json()}
    assert {"Team stand-up", "Badminton", "Call: Aarav & Riya"} <= titles


@pytest.mark.parametrize("title", ["Zindagi Na Milegi Dobara", "Laapataa Ladies"])
def test_a_film_is_booked_when_both_are_free(visit, title):
    ask = visit()
    board = ask("Aarav", "GET", "/board").json()
    [film] = [i for i in board["items"] + board["shared"] if i["title"] == title]
    [riya] = [person for person in board["linked"] if person["nickname"] == "Riya"]
    if title == "Laapataa Ladies":
        assert ask("Aarav", "PUT", f"/board/{film['id']}/me-too").status_code == 204
    booked = ask(
        "Aarav", "POST", f"/board/{film['id']}/watch", json={"person_id": riya["person_id"]}
    )
    assert booked.status_code == 200, booked.text
    assert "/demo/meet/" in booked.json()["join_url"]
    # Riya sees it too, in her own chat.
    assert title in ask("Riya", "GET", "/chat/messages").text


def test_the_visitor_can_answer_riya(visit):
    ask = visit()
    cards = [m["card"] for m in ask("Aarav", "GET", "/chat/messages").json() if m["card"]]
    [question] = [
        c for c in cards if c["kind"] == "moment" and c["state"] == "asking" and not c["is_mine"]
    ]
    said = {"start": question["options"][0], "round": question["round"]}
    answered = ask("Aarav", "POST", f"/moments/{question['moment_id']}/answer", json=said)
    assert answered.status_code == 204, answered.text


def moments_of(ask, name):
    cards = [m["card"] for m in ask(name, "GET", "/chat/messages").json() if m["card"]]
    return [card for card in cards if card["kind"] == "moment"]


def test_the_agents_have_settled_a_meeting_with_kabir(visit):
    ask = visit()
    [mine] = [c for c in moments_of(ask, "Aarav") if c["nickname"] == "Kabir"]
    [his] = moments_of(ask, "Kabir")
    assert (mine["state"], mine["way"]) == ("agreed", "in_person")
    assert mine["chosen_start"] == his["chosen_start"]
    # Neither has anything else then, and both have it in their calendar.
    start = datetime.fromisoformat(mine["chosen_start"])
    span = {
        "start": start.isoformat(),
        "end": (start + timedelta(minutes=mine["minutes"])).isoformat(),
    }
    for name in ("Aarav", "Kabir"):
        [event] = ask(name, "GET", "/calendar/events", params=span).json()
        assert event["title"] == "Meet: Aarav & Kabir"


def test_the_visitor_can_be_meera_and_say_yes(visit):
    ask = visit()
    [question] = moments_of(ask, "Meera")
    assert (question["state"], question["is_mine"]) == ("asking", False)
    said = {"start": question["options"][0], "round": question["round"]}
    path = f"/moments/{question['moment_id']}/answer"
    assert ask("Meera", "POST", path, json=said).status_code == 204
    [answered, *_] = [c for c in moments_of(ask, "Aarav") if c["nickname"] == "Meera"]
    assert answered["state"] == "agreed"


@pytest.mark.parametrize("name", ["Riya", "Kabir", "Meera"])
def test_everyone_has_a_life_of_their_own(visit, name):
    ask = visit()
    span = {"start": now().isoformat(), "end": (now() + timedelta(days=7)).isoformat()}
    assert len(ask(name, "GET", "/calendar/events", params=span).json()) >= 5
    assert ask(name, "GET", "/home").json()["reminders"]
    assert ask(name, "GET", "/memories").json()
    assert len(ask(name, "GET", "/board").json()["items"]) >= 2
    assert len(ask(name, "GET", "/chat/messages").json()) >= 3


def test_a_call_has_a_link_that_opens_and_a_meeting_has_none(web, visit):
    links = {
        c["nickname"]: c["join_url"] for c in moments_of(visit(), "Aarav") if c["chosen_start"]
    }
    assert links["Kabir"] is None
    where = links["Riya"].removeprefix("http://localhost:8000")
    assert where.startswith("/demo/meet/")
    assert "no real meeting" in web.get(where).text


def test_two_visitors_share_nothing(visit):
    one, other = visit(), visit()
    one("Aarav", "POST", "/board", json={"kind": "film", "title": "Only mine"})
    assert "Only mine" in one("Riya", "GET", "/board").text
    for name in ("Aarav", "Riya"):
        assert "Only mine" not in other(name, "GET", "/board").text


@pytest.mark.parametrize("header", [{}, {"X-Demo-User": "me"}, {"X-Demo-User": str(uuid4())}])
def test_only_someone_from_a_visit_gets_in(web, header):
    assert web.get("/demo/v1/me", headers=header).status_code == 401
    assert web.get("/demo/v1/home", headers=header).status_code == 401


def test_the_real_app_never_hears_of_it(web, app, visit):
    ask = visit()
    assert app.state.accounts.rows == {} and app.state.people.rows == {}
    assert app.state.voice.chat.rows == {} and app.state.voice.moments.rows == {}
    assert talks.store().rows == {}
    assert web.post("/v1/visit").status_code == 404
    real = web.get("/v1/login").json()
    demo = web.get("/demo/v1/login").json()
    assert (real["has_visitor_demo"], real["is_visitor_demo"]) == (True, False)
    assert (demo["has_visitor_demo"], demo["is_visitor_demo"]) == (False, True)
    assert ask("Aarav", "GET", "/home").status_code == 200


def test_it_is_there_only_when_asked_for(tmp_path):
    voice = VoiceSettings(_env_file=None, app_env="development", local_files_dir=tmp_path)
    app = create_app(Settings(_env_file=None, app_env="development"), voice)
    with TestClient(app) as web:
        assert web.get("/v1/login").json()["has_visitor_demo"] is False
        assert web.post("/demo/v1/visit").status_code in (404, 405)


def test_a_public_address_can_have_it_and_keeps_its_own_login(monkeypatch, tmp_path):
    """Real accounts still need Google there. The demo is given none of the keys."""
    from app.demo.app import make_demo

    settings = Settings(
        _env_file=None,
        public_url="https://agara.example",
        public_demo=True,
        supabase_url="https://x.supabase.co",
        supabase_publishable_key="public",
        google_client_id="id",
        google_client_secret="secret",
    )
    voice = VoiceSettings(
        _env_file=None,
        public_url="https://agara.example",
        database_url="postgresql://nobody@localhost/none",
        supabase_url="https://x.supabase.co",
        supabase_service_key="service",
        sarvam_demo_daily_rupees=7,
    )
    demo = make_demo(create_app, settings, voice)
    assert demo.state.google is None and demo.openapi_url is None
    inside = demo.state.voice.settings
    assert inside.database_url is None and inside.supabase_service_key is None
    assert inside.public_url == "https://agara.example/demo"
    assert inside.sarvam_daily_rupees == 7
