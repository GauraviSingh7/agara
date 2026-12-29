"""The bell: a short line when someone links with you, or puts something up on their board."""

from .test_board import put_up
from .test_links import asha, bina, cara, client, linked  # noqa: F401


def alerts(account):
    found = account("GET", "/alerts")
    assert found.status_code == 200, found.text
    return found.json()


def lines(account):
    return [(item["kind"], item["nickname"], item["title"]) for item in alerts(account)["items"]]


def test_answering_an_invite_tells_the_one_who_sent_it(asha, bina):  # noqa: F811
    hers = asha.add("Bina di")
    assert bina.answer(asha.invite(hers)).status_code == 204
    found = alerts(asha)
    assert found["unread"] == 1
    [item] = found["items"]
    assert (item["kind"], item["nickname"], item["person_id"]) == ("linked", "Bina di", hers)
    assert (item["title"], item["is_read"]) == (None, False)
    # Bina did it, so she has nothing to hear. And it is no longer said in the chat.
    assert alerts(bina) == {"unread": 0, "items": []}
    assert [m for m in asha("GET", "/chat/messages").json() if m["card"]] == []


def test_something_new_on_the_board_tells_everyone_linked(asha, bina, cara, linked):  # noqa: F811
    _, theirs = linked
    asha.add("Cara")
    put_up(asha, title="Piku")
    put_up(asha, title="Secret", is_private=True)
    [item] = alerts(bina)["items"]
    assert (item["kind"], item["nickname"], item["person_id"]) == ("board", "Asha", theirs)
    assert item["title"] == "Piku"
    # Not linked, and her own: nothing.
    assert alerts(cara)["items"] == []
    assert [item["kind"] for item in alerts(asha)["items"]] == ["linked"]


def test_reading_them_clears_the_count(asha, bina, linked):  # noqa: F811
    put_up(asha, title="Piku")
    assert alerts(bina)["unread"] == 1
    assert bina("POST", "/alerts/read").status_code == 204
    found = alerts(bina)
    assert found["unread"] == 0 and [item["is_read"] for item in found["items"]] == [True]
    # Only her own were read.
    assert alerts(asha)["unread"] == 1


def test_the_newest_is_first(asha, bina, linked):  # noqa: F811
    for title in ("Piku", "Dune", "Lunchbox"):
        put_up(asha, title=title)
    assert [title for _, _, title in lines(bina)] == ["Lunchbox", "Dune", "Piku"]


def test_an_item_that_is_gone_or_kept_private_is_not_told(asha, bina, linked):  # noqa: F811
    gone, hidden = put_up(asha, title="Piku"), put_up(asha, title="Dune")
    assert asha("DELETE", f"/board/{gone}").status_code == 204
    assert asha("PUT", f"/board/{hidden}", {"kind": "film", "title": "Dune", "is_private": True})
    assert lines(bina) == [] and alerts(bina)["unread"] == 0


def test_unlinking_takes_their_board_out_of_the_bell(asha, bina, linked):  # noqa: F811
    hers, _ = linked
    put_up(asha, title="Piku")
    assert asha("DELETE", f"/people/{hers}/link").status_code == 204
    assert lines(bina) == []


def test_an_item_shared_later_is_told_then(asha, bina, linked):  # noqa: F811
    item = put_up(asha, title="Dune", is_private=True)
    assert lines(bina) == []
    assert asha("PUT", f"/board/{item}", {"kind": "film", "title": "Dune"}).is_success
    assert lines(bina) == [("board", "Asha", "Dune")]


def test_a_broken_bell_never_stops_the_board(client, asha, bina, linked, monkeypatch):  # noqa: F811
    async def broken(_alert):
        raise RuntimeError("the database said no")

    monkeypatch.setattr(client.app.state.voice.alerts, "add", broken)
    put_up(asha, title="Piku")
    assert [item["title"] for item in bina("GET", "/board").json()["shared"]] == ["Piku"]


async def test_after_call_retries_leave_one_bell_line(context):
    from uuid import uuid4

    from app.features.alerts.service import alerts
    from app.features.chat.inbox import tell
    from app.features.chat.models import TalkedCard

    from .conftest import DADI, OM

    call = uuid4()
    for _ in range(2):
        await tell(context, OM, TalkedCard(person_id=DADI.id), call, "talked?")
    found = await alerts(context, OM)
    assert [(item.kind, item.person_id) for item in found.items] == [("talked", DADI.id)]


async def test_a_line_from_the_chat_knows_its_card(context):
    """Pressing "Did you two talk?" in the bell opens the chat at that very card."""
    from uuid import uuid4

    from app.features.alerts.service import alerts
    from app.features.chat.inbox import tell
    from app.features.chat.models import TalkedCard

    from .conftest import DADI, OM

    await tell(context, OM, TalkedCard(person_id=DADI.id), uuid4(), "talked?")
    [item] = (await alerts(context, OM)).items
    shown = [message.id for message in await context.chat.latest(OM)]
    assert item.message_id in shown


async def test_a_reply_knows_its_card(context):
    from uuid import uuid4

    from app.features.alerts.service import alerts
    from app.features.chat.inbox import tell_reply
    from app.features.thoughts.models import Thought

    from .conftest import DADI, OM

    await tell_reply(context, Thought(uuid4(), OM, DADI.id, "text", "them", uuid4(), words="haan"))
    [item] = [item for item in (await alerts(context, OM)).items if item.kind == "reply"]
    assert item.message_id in [message.id for message in await context.chat.latest(OM)]


async def test_a_call_called_off_knows_its_card(context):
    from uuid import UUID

    from app.features.alerts.service import alerts, call_changed
    from app.features.chat.inbox import message_of

    from .conftest import DADI, OM
    from .test_links import between

    other = UUID(int=99)
    moment = between(OM, str(DADI.id), other, 24)
    await call_changed(context, moment, other, "cancelled", moment.id, "withdrawn")
    [item] = (await alerts(context, OM)).items
    assert item.message_id == message_of(moment.id, "withdrawn", OM)
