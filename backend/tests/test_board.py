"""The board: everyone linked sees it, except what is kept private, and nobody else ever does."""

import pytest

from app.agent.in_person import asks_for_call, asks_to_meet
from app.features.board import service
from app.voice.dev import DEMO_RIYA, DEMO_USER

from .test_account import SETUP
from .test_links import As, asha, bina, cara, client, linked  # noqa: F401

PIKU = {"kind": "film", "title": "Piku"}
POSTER = "https://upload.wikimedia.org/wikipedia/en/5/5f/Piku_(film).jpg"


def put_up(account, **more):
    made = account("POST", "/board", PIKU | more)
    assert made.status_code == 201, made.text
    return made.json()["id"]


def mine(account):
    return account("GET", "/board").json()["items"]


def shared(account):
    return account("GET", "/board").json()["shared"]


def test_everyone_linked_sees_it_and_nobody_else(asha, bina, cara, linked):  # noqa: F811
    hers, theirs = linked
    # In her circle, and not linked.
    asha.add("Cara")
    put_up(asha, byline="Shoojit Sircar", year=2015, picture=POSTER)
    [seen] = shared(bina)
    assert (seen["title"], seen["nickname"], seen["person_id"]) == ("Piku", "Asha", theirs)
    assert (seen["byline"], seen["year"], seen["picture"]) == ("Shoojit Sircar", 2015, POSTER)
    assert cara("GET", "/board").json() == {"items": [], "shared": [], "linked": []}
    assert shared(asha) == []
    assert asha("GET", "/board").json()["linked"] == [{"person_id": hers, "nickname": "Bina di"}]


def test_what_you_keep_to_yourself_stays_yours(asha, bina, linked):  # noqa: F811
    item = put_up(asha, is_private=True)
    assert shared(bina) == [] and mine(asha)[0]["is_private"] is True
    assert bina("PUT", f"/board/{item}/me-too").status_code == 404

    asha("PUT", f"/board/{item}", PIKU)
    assert bina("PUT", f"/board/{item}/me-too").status_code == 204
    asha("PUT", f"/board/{item}", PIKU | {"is_private": True})
    assert shared(bina) == [] and mine(asha)[0]["me_too"] == []


def test_me_too_is_seen_by_both_and_can_be_taken_back(asha, bina, linked):  # noqa: F811
    hers, _ = linked
    item = put_up(asha)
    for method, on in (("PUT", True), ("PUT", True), ("DELETE", False), ("PUT", True)):
        assert bina(method, f"/board/{item}/me-too").status_code == 204
        assert shared(bina)[0]["me_too"] is on
        named = [{"person_id": hers, "nickname": "Bina di"}] if on else []
        assert mine(asha)[0]["me_too"] == named
    # It is not for the owner to say.
    assert asha("PUT", f"/board/{item}/me-too").status_code == 404


def test_others_cannot_change_it(asha, bina, linked):  # noqa: F811
    item = put_up(asha)
    assert bina("PUT", f"/board/{item}", PIKU | {"title": "Changed"}).status_code == 404
    assert bina("DELETE", f"/board/{item}").status_code == 404
    assert mine(asha)[0]["title"] == "Piku"


def test_done_with_stars_and_a_review(asha, bina, linked):  # noqa: F811
    item = put_up(asha)
    done = PIKU | {"state": "done", "rating": 4, "review": "  Made me call Baba.  "}
    assert asha("PUT", f"/board/{item}", done).json()["review"] == "Made me call Baba."
    [seen] = shared(bina)
    assert (seen["state"], seen["rating"], seen["review"]) == ("done", 4, "Made me call Baba.")

    # Wanting to see it again keeps the review, for its owner only.
    asha("PUT", f"/board/{item}", done | {"state": "want"})
    assert mine(asha)[0]["rating"] == 4
    assert (shared(bina)[0]["rating"], shared(bina)[0]["review"]) == (None, None)


@pytest.mark.parametrize("by_asha", [True, False])
def test_unlinking_hides_it_from_both(asha, bina, linked, by_asha):  # noqa: F811
    hers, theirs = linked
    item = put_up(asha)
    put_up(bina)
    bina("PUT", f"/board/{item}/me-too")
    assert shared(asha) and shared(bina)
    account, person = (asha, hers) if by_asha else (bina, theirs)
    assert account("DELETE", f"/people/{person}/link").status_code == 204
    assert shared(asha) == shared(bina) == []
    assert bina("PUT", f"/board/{item}/me-too").status_code == 404

    # Linking again brings back the boards, and not what was said on them.
    assert bina.answer(asha.invite(hers), person_id=theirs).status_code == 204
    assert shared(bina) == []
    assert asha.confirm(hers).status_code == 204
    assert shared(bina)[0]["me_too"] is False and mine(asha)[0]["me_too"] == []


def test_removing_the_person_hides_it_from_both(asha, bina, linked):  # noqa: F811
    _, theirs = linked
    put_up(asha)
    put_up(bina)
    assert bina("DELETE", f"/people/{theirs}").is_success
    assert shared(asha) == shared(bina) == []


def test_the_demo_accounts_see_each_other(client):  # noqa: F811
    om, riya = As(client, DEMO_USER), As(client, DEMO_RIYA)
    for account in (om, riya):
        assert account("PUT", "/me", SETUP).is_success
    put_up(om)
    assert shared(riya)[0]["title"] == "Piku"


def test_removing_an_item(asha, bina, linked):  # noqa: F811
    item = put_up(asha)
    bina("PUT", f"/board/{item}/me-too")
    assert asha("DELETE", f"/board/{item}").status_code == 204
    assert mine(asha) == shared(bina) == []
    assert asha("DELETE", f"/board/{item}").status_code == 404


def test_the_newest_is_first(asha):  # noqa: F811
    for title in ("One", "Two", "Three"):
        put_up(asha, title=title)
    assert [item["title"] for item in mine(asha)] == ["Three", "Two", "One"]


@pytest.mark.parametrize(
    "wrong",
    [
        {"title": "   "},
        {"title": "x" * 121},
        {"title": "a\x00b"},
        {"kind": "song"},
        {"rating": 6},
        {"rating": 0},
        {"review": "x" * 501},
        {"link": "http://letterboxd.com/film/piku/"},
        {"link": "javascript:alert(1)"},
        {"link": "https://"},
        {"link": "https://goodreads.com@evil.test/"},
        {"link": "https://a.test/" + "x" * 500},
        {"picture": "https://evil.test/track.gif"},
        {"picture": "https://upload.wikimedia.org.evil.test/wikipedia/a.jpg"},
        {"picture": POSTER + "?who=asha"},
    ],
)
def test_what_cannot_be_put_up(asha, wrong):  # noqa: F811
    assert asha("POST", "/board", PIKU | wrong).status_code == 422
    assert mine(asha) == []


def test_a_full_board_says_so(asha, monkeypatch):  # noqa: F811
    monkeypatch.setattr(service, "MOST", 1)
    put_up(asha)
    assert "full" in asha("POST", "/board", PIKU).json()["detail"]


@pytest.mark.parametrize("host", ["upload", "thumb"])
def test_a_poster_from_wikipedia(asha, host):  # noqa: F811
    poster = f"https://{host}.wikimedia.org/wikipedia/en/8/8e/Dune_%282021_film%29.jpg"
    put_up(asha, picture=poster)
    assert mine(asha)[0]["picture"] == poster


# What the board and Explore write in the chat, in frontend/src/features/board/words.ts.
@pytest.mark.parametrize(
    "said",
    [
        "I want to meet Riya this week to watch Piku",
        "I want to meet Riya this week for Kala Ghoda Festival",
        "इस हफ़्ते Riya से मिलना है, साथ में Piku देखने के लिए",
        "इस हफ़्ते Riya से मिलना है, साथ में Kala Ghoda Festival जाने के लिए",
    ],
)
def test_a_film_or_an_outing_is_a_meeting(said):
    assert asks_to_meet(said)


@pytest.mark.parametrize(
    "said",
    [
        "I want to talk to Riya this week about The Hobbit",
        "इस हफ़्ते Riya से The Hobbit के बारे में बात करनी है",
    ],
)
def test_a_book_is_a_call(said):
    assert asks_for_call(said) and not asks_to_meet(said)
