"""Adding people from Google Contacts. Google is replaced by a stand-in.

Only read access is asked for, once. The list is held for a few minutes for the person to tick
who to add, and only those are kept. Google's key is given back as soon as the list is read.
"""

from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from app.calendar.google_oauth import CALENDAR_SCOPES
from app.features.contacts import CONTACTS_SCOPE

from .test_calendar_connect import HEADERS, OTHER, Google, client  # noqa: F401

CONNECTIONS = [
    {
        "names": [{"displayName": "Nani"}],
        "phoneNumbers": [{"value": "098765 43210", "canonicalForm": "+919876543210"}],
    },
    {"names": [{"displayName": "Riya Sharma"}], "phoneNumbers": [{"value": "+91 91234 56789"}]},
    {"names": [{"displayName": "Plumber"}]},
    {"phoneNumbers": [{"value": "+91 90000 00000"}]},  # no name: not shown
]


class People(Google):
    """The stand-in, also answering Google's People API."""

    def __init__(self):
        super().__init__()
        self.scope = CONTACTS_SCOPE
        self.connections = CONNECTIONS

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if request.url.path == "/v1/people/me/connections":
            self.asked.append(request)
            return httpx.Response(200, json={"connections": self.connections})
        return super().__call__(request)


@pytest.fixture
def google(monkeypatch):
    stand_in, real = People(), httpx.AsyncClient
    monkeypatch.setattr(
        httpx,
        "AsyncClient",
        lambda **kwargs: real(**kwargs | {"transport": httpx.MockTransport(stand_in)}),
    )
    return stand_in


def add(client, who, body):  # noqa: F811
    return client.post("/v1/contacts/add", headers=who, json=body)


def start(client, who=HEADERS) -> dict:  # noqa: F811
    url = client.post("/v1/contacts/connect", headers=who).json()["url"]
    return parse_qs(urlparse(url).query)


def finish(client, asked, code="code") -> str:  # noqa: F811
    answer = client.get("/v1/calendar/callback", params={"state": asked["state"][0], "code": code})
    assert answer.status_code == 303
    return answer.headers["location"]


def test_only_read_access_to_contacts_is_asked_for(client, google):  # noqa: F811
    asked = start(client)
    assert asked["scope"] == [CONTACTS_SCOPE]
    # The address Google already knows from linking a calendar, so nothing new to set up.
    assert asked["redirect_uri"] == ["http://localhost:8000/v1/calendar/callback"]
    assert "access_type" not in asked or asked["access_type"] == ["online"]


def test_the_list_is_only_yours(client, google):  # noqa: F811
    assert finish(client, start(client)) == "http://localhost:8000/people/import?contacts=ready"
    shown = client.get("/v1/contacts", headers=HEADERS).json()
    assert [(c["name"], c["phone"]) for c in shown["contacts"]] == [
        ("Nani", "+919876543210"),
        ("Plumber", None),
        ("Riya Sharma", "+91 91234 56789"),
    ]
    assert client.get("/v1/contacts", headers=OTHER).json()["contacts"] == []
    # Reading contacts links no calendar.
    assert not client.get("/v1/calendar", headers=HEADERS).json()["is_connected"]


def test_only_the_people_ticked_are_added_and_the_rest_forgotten(client, google):  # noqa: F811
    finish(client, start(client))
    contacts = client.get("/v1/contacts", headers=HEADERS).json()["contacts"]
    nani = next(c for c in contacts if c["name"] == "Nani")
    answer = add(client, HEADERS, {"ids": [nani["id"]], "language": "hi-IN"})
    assert answer.status_code == 200
    assert [p["nickname"] for p in answer.json()["added"]] == ["Nani"]
    people = client.get("/v1/people", headers=HEADERS).json()
    assert [(p["nickname"], p["phone"], p["has_whatsapp"]) for p in people] == [
        ("Nani", "+919876543210", True)
    ]
    # Nobody else from the list was kept.
    assert client.get("/v1/contacts", headers=HEADERS).json()["contacts"] == []


def test_someone_who_cannot_be_added_is_said_so_and_the_rest_still_are(client, google):  # noqa: F811
    google.connections = [
        {"names": [{"displayName": "12"}], "phoneNumbers": [{"value": "+91 91234 56789"}]},
        {"names": [{"displayName": "Bua"}]},
    ]
    finish(client, start(client))
    ids = [c["id"] for c in client.get("/v1/contacts", headers=HEADERS).json()["contacts"]]
    answer = add(client, HEADERS, {"ids": ids, "language": "hi-IN"}).json()
    assert [p["nickname"] for p in answer["added"]] == ["Bua"]
    assert answer["skipped"] == [{"name": "12", "why": "Write the name you call them by."}]
    # Without a number, Bua can only be reached once one is added.
    bua = client.get("/v1/people", headers=HEADERS).json()[0]
    assert (bua["phone"], bua["has_whatsapp"]) == (None, False)


def test_a_number_without_its_country_code_is_left_out(client, google):  # noqa: F811
    google.connections = [
        {"names": [{"displayName": "Chachi"}], "phoneNumbers": [{"value": "98765 43210"}]},
    ]
    finish(client, start(client))
    ids = [c["id"] for c in client.get("/v1/contacts", headers=HEADERS).json()["contacts"]]
    answer = add(client, HEADERS, {"ids": ids, "language": "hi-IN"}).json()
    assert (answer["without_number"], answer["skipped"]) == (["Chachi"], [])
    # Never guessed. A link still works, as WhatsApp then asks which chat to send it in.
    chachi = client.get("/v1/people", headers=HEADERS).json()[0]
    assert (chachi["phone"], chachi["has_whatsapp"]) == (None, True)


def test_each_person_keeps_their_own_language(client, google):  # noqa: F811
    finish(client, start(client))
    contacts = client.get("/v1/contacts", headers=HEADERS).json()["contacts"]
    ids = {c["name"]: c["id"] for c in contacts}
    ticked = [ids["Nani"], ids["Riya Sharma"]]
    body = {"ids": ticked, "language": "en-IN", "languages": {ids["Nani"]: "hi-IN"}}
    added = add(client, HEADERS, body).json()["added"]
    assert {p["nickname"]: p["language"] for p in added} == {
        "Nani": "hi-IN",
        "Riya Sharma": "en-IN",
    }


def test_someone_elses_list_cannot_be_used(client, google):  # noqa: F811
    finish(client, start(client))
    ids = [c["id"] for c in client.get("/v1/contacts", headers=HEADERS).json()["contacts"]]
    answer = add(client, OTHER, {"ids": ids, "language": "en-IN"}).json()
    assert answer["added"] == []
    assert client.get("/v1/people", headers=OTHER).json() == []


def test_an_unticked_permission_is_noticed(client, google):  # noqa: F811
    google.scope = "openid"
    assert finish(client, start(client)).endswith("/people/import?contacts=incomplete")
    assert client.get("/v1/contacts", headers=HEADERS).json()["contacts"] == []


def test_saying_no_at_google_adds_nothing(client, google):  # noqa: F811
    assert finish(client, start(client), code="").endswith("/people/import?contacts=failed")


def test_the_list_can_be_thrown_away(client, google):  # noqa: F811
    finish(client, start(client))
    assert client.delete("/v1/contacts", headers=HEADERS).status_code == 204
    assert client.get("/v1/contacts", headers=HEADERS).json()["contacts"] == []


def test_importing_contacts_leaves_a_linked_calendar_linked(client, google):  # noqa: F811
    """Giving Google's key back would take back everything Agara may do, the calendar too."""
    from .test_calendar_connect import finish as finish_calendar
    from .test_calendar_connect import start as start_calendar

    google.scope = " ".join(sorted(CALENDAR_SCOPES))
    finish_calendar(client, start_calendar(client))
    google.scope = CONTACTS_SCOPE
    assert finish(client, start(client)).endswith("contacts=ready")
    assert "/revoke" not in google.paths()
    assert client.get("/v1/calendar", headers=HEADERS).json()["is_connected"]
