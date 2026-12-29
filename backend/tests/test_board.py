"""The board: everyone linked sees it, except what is kept private, and nobody else ever does."""

from datetime import datetime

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
        named = [{"person_id": hers, "nickname": "Bina di", "watch": None}] if on else []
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
        {"kind": "music", "dedicated_to": "x" * 61},
        {"kind": "music", "picture": "https://is1-ssl.mzstatic.com.evil.test/image/thumb/a.jpg"},
        {"kind": "music", "picture": "https://evil.test/is1-ssl.mzstatic.com/image/thumb/a.jpg"},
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
        "I want to meet Riya this week for Kala Ghoda Festival",
        "इस हफ़्ते Riya से मिलना है, साथ में Kala Ghoda Festival जाने के लिए",
        "ਇਸ ਹਫ਼ਤੇ Riya ਨੂੰ ਮਿਲਣਾ ਹੈ, ਇਕੱਠੇ Kala Ghoda Festival ਜਾਣ ਲਈ",
        "या आठवड्यात Riya यांना भेटायचं आहे, सोबत Kala Ghoda Festival ला जाण्यासाठी",
        "এই সপ্তাহে Riya-এর সঙ্গে দেখা করতে চাই, একসঙ্গে Kala Ghoda Festival যাওয়ার জন্য",
    ],
)
def test_an_outing_is_a_meeting(said):
    assert asks_to_meet(said)


@pytest.mark.parametrize(
    "said",
    [
        "I want to talk to Riya this week about The Hobbit",
        "इस हफ़्ते Riya से The Hobbit के बारे में बात करनी है",
        "ਇਸ ਹਫ਼ਤੇ Riya ਨਾਲ The Hobbit ਬਾਰੇ ਗੱਲ ਕਰਨੀ ਹੈ",
        "या आठवड्यात Riya यांच्याशी The Hobbit बद्दल बोलायचं आहे",
        "এই সপ্তাহে Riya-এর সঙ্গে The Hobbit নিয়ে কথা বলতে চাই",
    ],
)
def test_a_book_is_a_call(said):
    assert asks_for_call(said) and not asks_to_meet(said)


APPLE = "https://is1-ssl.mzstatic.com/image/thumb/Music221/v4/bb/23/e5/cover.jpg/400x400bb.jpg"
SPOTIFY = "https://image-cdn-ak.spotifycdn.com/image/ab67616d00001e02baf89eb11ec7"
TUM_HI_HO = {
    "kind": "music",
    "title": "Tum Hi Ho",
    "byline": "Arijit Singh",
    "year": 2013,
    "link": "https://music.apple.com/in/album/tum-hi-ho/1073359?i=1073363",
}


@pytest.mark.parametrize("picture", [APPLE, SPOTIFY, "https://i.scdn.co/image/ab67616d0000b273aa"])
def test_music_with_its_cover_and_who_it_is_for(asha, bina, linked, picture):  # noqa: F811
    asha("POST", "/board", TUM_HI_HO | {"picture": picture, "dedicated_to": "Dadi"})
    [seen] = shared(bina)
    assert (seen["kind"], seen["title"], seen["picture"]) == ("music", "Tum Hi Ho", picture)
    assert seen["dedicated_to"] == "Dadi"
    assert mine(asha)[0]["dedicated_to"] == "Dadi"


def test_who_it_is_for_can_be_changed_and_taken_away(asha):  # noqa: F811
    item = put_up(asha, **TUM_HI_HO, dedicated_to="Dadi")
    asha("PUT", f"/board/{item}", TUM_HI_HO | {"dedicated_to": "  Nana  "})
    assert mine(asha)[0]["dedicated_to"] == "Nana"
    asha("PUT", f"/board/{item}", TUM_HI_HO | {"dedicated_to": ""})
    assert mine(asha)[0]["dedicated_to"] is None


@pytest.mark.parametrize("kind", ["film", "book", "outing", "music"])
def test_anything_can_be_for_someone(asha, bina, linked, kind):  # noqa: F811
    put_up(asha, kind=kind, dedicated_to="Dadi")
    assert mine(asha)[0]["dedicated_to"] == "Dadi"
    assert shared(bina)[0]["dedicated_to"] == "Dadi"


def test_music_has_stars_and_a_review_like_the_rest(asha, bina, linked):  # noqa: F811
    item = put_up(asha, **TUM_HI_HO, state="want")
    asha(
        "PUT",
        f"/board/{item}",
        TUM_HI_HO | {"state": "done", "rating": 5, "review": "Dadi hummed it"},
    )
    [seen] = shared(bina)
    assert (seen["state"], seen["rating"], seen["review"]) == ("done", 5, "Dadi hummed it")


# What the board writes in the chat for music, in frontend/src/features/board/words.ts. Listening
# together is a call, as it is for a book.
@pytest.mark.parametrize(
    "said",
    [
        "I want to talk to Riya this week about Tum Hi Ho",
        "इस हफ़्ते Riya से Tum Hi Ho के बारे में बात करनी है",
        "ਇਸ ਹਫ਼ਤੇ Riya ਨਾਲ Tum Hi Ho ਬਾਰੇ ਗੱਲ ਕਰਨੀ ਹੈ",
        "या आठवड्यात Riya यांच्याशी Tum Hi Ho बद्दल बोलायचं आहे",
        "এই সপ্তাহে Riya-এর সঙ্গে Tum Hi Ho নিয়ে কথা বলতে চাই",
    ],
)
def test_music_is_a_call(said):
    assert asks_for_call(said) and not asks_to_meet(said)


def test_each_item_says_when_it_went_up(asha, bina, linked):  # noqa: F811
    made = asha("POST", "/board", PIKU).json()
    assert made["created_at"]
    [mine_] = mine(asha)
    [theirs] = shared(bina)
    # The same moment, whatever zone the database writes it in.
    moment = datetime.fromisoformat
    assert moment(mine_["created_at"]) == moment(theirs["created_at"]) == moment(made["created_at"])
    # Changing it keeps the day it went up.
    asha("PUT", f"/board/{made['id']}", PIKU | {"review": "Lovely"})
    assert moment(mine(asha)[0]["created_at"]) == moment(made["created_at"])
