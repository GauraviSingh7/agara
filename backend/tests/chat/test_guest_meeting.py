"""Dadi has no app, and Om asks to meet her. Her link says it is a meeting, and where."""

from dataclasses import replace
from datetime import time, timedelta
from html import unescape
from uuid import uuid4

import pytest

from app.voice.context import Profile

from ..conftest import OM, TZ
from .conftest import cards
from .test_agents_agree import INDIA, at, day

MEETING = "Meet Dadi at Blue Tokai on Saturday"


@pytest.fixture(autouse=True)
def numbered(context):
    """Om has a number he could share, as far as his profile goes."""
    context.directory.profiles = {OM: Profile("Om", "en-IN", phone="+91 98765 43210")}


@pytest.fixture
def ask(om, plan, yes):
    """Om asked to meet Dadi. Returns his card, his share and the key in her link."""

    def _ask(words=MEETING, **filled):
        filled = {"day": "saturday", "where": "named", "place_said": "Blue Tokai"} | filled
        card = yes(om, plan(om, words, "Dadi", **filled), "See you?").json()["card"]
        share = om.post(f"/v1/thoughts/{card['thought_id']}/link").json()
        return card, share, share["url"].split("/g/")[1]

    return _ask


def shown(guest, token) -> dict:
    return guest.get(f"/v1/guest/{token}").json()


@pytest.mark.parametrize(
    "words, filled, place",
    [
        (
            MEETING,
            {},
            {
                "kind": "named",
                "words": "Blue Tokai",
                "map_url": "https://www.google.com/maps/search/?api=1&query=Blue+Tokai",
            },
        ),
        (
            "Can I see Dadi near the station on Saturday?",
            {"where": "near", "place_said": "near the station"},
            {
                "kind": "near",
                "words": "near the station",
                "map_url": "https://www.google.com/maps/search/?api=1&query=near+the+station",
            },
        ),
        # Om's own home is his to her, and hers is her own.
        (
            "Lunch with Dadi at my house on Saturday",
            {"place_said": None},
            {"kind": "their_home", "words": None, "map_url": None},
        ),
        (
            "Lunch with Dadi at her house on Saturday",
            {"where": "their_home", "place_said": None},
            {"kind": "my_home", "words": None, "map_url": None},
        ),
        (
            "I want to meet Dadi on Saturday",
            {"where": "not_said", "place_said": None},
            {"kind": "open", "words": None, "map_url": None},
        ),
    ],
)
def test_her_page_says_it_is_a_meeting_and_where(guest, ask, words, filled, place):
    _, _, token = ask(words, **filled)
    moment = shown(guest, token)["moment"]
    assert (moment["way"], moment["place"], moment["join_url"]) == ("in_person", place, None)


def test_the_message_and_preview_never_say_where(guest, ask):
    _, share, token = ask()
    assert share["message"].startswith("Dadi, Om से मिलने का समय चुनिए :)\n")
    page = unescape(guest.get(f"/g/{token}").text)
    assert 'content="Dadi, Om से मिलने का समय चुनिए"' in page
    for text in (share["message"], share["whatsapp_url"], page):
        assert "Tokai" not in text and "maps" not in text


def test_an_english_reader_gets_english(guest, ask, circles):
    circles[OM][0] = replace(circles[OM][0], language="en-IN")
    _, share, token = ask()
    assert share["message"].startswith("Hi Dadi, Om would like to meet you :)\n")
    assert "<title>Dadi, pick a time to meet Om</title>" in guest.get(f"/g/{token}").text


def test_no_number_is_offered_or_shown_for_a_meeting(om, guest, ask):
    card, share, token = ask()
    assert share["my_phone"] is None
    # Even if something asked for it anyway.
    om.patch(f"/v1/thoughts/{card['thought_id']}/link", json={"share_phone": True})
    assert shown(guest, token)["from_phone"] is None


def test_a_call_looks_as_before(om, guest, plan, yes):
    card = yes(om, plan(om, "Dadi se baat karni hai", "Dadi"), "When?").json()["card"]
    url = f"/v1/thoughts/{card['thought_id']}/link"
    share = om.post(url).json()
    token = share["url"].split("/g/")[1]
    assert share["message"].startswith("Dadi, Om से बात करने का समय चुनिए :)\n")
    assert share["my_phone"] == "+919876543210"
    om.patch(url, json={"share_phone": True})
    seen = shown(guest, token)
    assert seen["from_phone"] == "+919876543210"
    assert (seen["moment"]["way"], seen["moment"]["place"]) == ("phone", None)
    assert "Om ने आपके लिए कुछ भेजा है" in guest.get(f"/g/{token}").text


@pytest.mark.parametrize("answered", ["none of these", "a tap"])
def test_her_own_words_offer_new_times_for_the_meeting(om, guest, ask, reader, answered):
    words = "Lunch with Dadi at Blue Tokai on Saturday"
    card, _, token = ask(words)
    start = card["options"][0] if answered == "a tap" else None
    guest.post(f"/v1/guest/{token}/time", json={"start": start})

    other = (day(0).start + timedelta(days=10)).strftime("%A").lower()
    is_busy = start is not None
    # For an agreed lunch she says that day no longer works.
    said = (at(start).astimezone(INDIA).strftime("%A").lower()) if is_busy else other
    reader.filled = {
        "is_about_talking": True,
        "time_said": said,
        "day": said,
        "is_busy_then": is_busy,
    }
    data = {"kind": "text", "client_id": str(uuid4()), "words": said, "agrees": "true"}
    assert guest.post(f"/v1/guest/{token}/reply", data=data).status_code == 201

    offer = cards(om)[-1]
    assert (offer["kind"], offer["way"]) == ("move", "in_person")
    assert offer["place"]["words"] == "Blue Tokai" and offer["options"]
    # Still a lunch, and still 90 minutes.
    assert all(
        time(12, 30) <= at(o).astimezone(TZ).time() <= time(13, 30) for o in offer["options"]
    )

    done = om.post(f"/v1/chat/messages/{om.get('/v1/chat/messages').json()[-1]['id']}/yes", json={})
    assert done.json()["card"]["state"] == "asking"
    moment = shown(guest, token)["moment"]
    assert (moment["way"], moment["minutes"]) == ("in_person", 90)
    assert moment["place"]["words"] == "Blue Tokai" and moment["options"] == offer["options"]
