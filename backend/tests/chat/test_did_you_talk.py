"""After a call, the chat asks "Did you two talk?", and the answer is kept on the card."""

from uuid import uuid4

from app.features.chat.inbox import tell
from app.features.chat.models import TalkedCard

from ..conftest import DADI, OM


async def ask(context, owner=OM, person=DADI) -> str:
    about = uuid4()
    await tell(context, owner, TalkedCard(person_id=person.id), about, "talked?")
    [message] = [m for m in context.chat.rows.values() if m.owner_id == owner]
    return str(message.id)


def talked_cards(client) -> list[dict]:
    return [m["card"] for m in client.get("/v1/chat/messages").json() if m["card"]]


async def test_the_question_names_who_it_is_about(context, om):
    await ask(context)

    [card] = talked_cards(om)
    assert card == {
        "kind": "talked", "nickname": "Dadi", "person_id": str(DADI.id), "language": "hi-IN",
        "answer": None, "way": "meet",
    }


async def test_yes_is_kept_on_the_card(context, om):
    message_id = await ask(context)

    r = om.post(f"/v1/chat/messages/{message_id}/talked", json={"talked": True})

    assert r.status_code == 200, r.text
    assert r.json()["card"]["answer"] == "yes"
    assert talked_cards(om)[0]["answer"] == "yes"


async def test_no_answer_is_kept_too(context, om):
    message_id = await ask(context)

    r = om.post(f"/v1/chat/messages/{message_id}/talked", json={"talked": False})

    assert r.json()["card"]["answer"] == "no"


async def test_the_first_answer_counts(context, om):
    message_id = await ask(context)
    om.post(f"/v1/chat/messages/{message_id}/talked", json={"talked": False})

    r = om.post(f"/v1/chat/messages/{message_id}/talked", json={"talked": True})

    assert r.json()["card"]["answer"] == "no"


async def test_nobody_answers_for_someone_else(context, om, riya):
    message_id = await ask(context)

    r = riya.post(f"/v1/chat/messages/{message_id}/talked", json={"talked": True})

    assert r.status_code == 404
    assert talked_cards(om)[0]["answer"] is None


async def test_about_someone_who_left_the_circle_shows_nothing(context, om):
    await ask(context)
    context.directory.circles[OM] = []

    assert talked_cards(om) == []
