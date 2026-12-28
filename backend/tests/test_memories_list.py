"""What someone told their agent or wrote down: all theirs alone, not just the latest chat."""

from datetime import timedelta
from uuid import UUID

import pytest

from app.features.memories.models import Fact
from app.features.moments.models import now

from .test_links import ASHA, BINA, As, asha, bina, client, linked  # noqa: F401


def keep(client, owner, person, words, kind="note", age=0):  # noqa: F811
    fact = Fact(
        owner_id=owner,
        person_id=person,
        kind=kind,
        words=words,
        created_at=now() - timedelta(minutes=age),
    )

    async def save():
        await client.app.state.voice.memories.save(fact, [])

    client.portal.call(save)
    return str(fact.id)


def told(account):
    return account("GET", "/memories")


def test_nothing_told_is_an_empty_list(asha):  # noqa: F811
    assert told(asha).json() == []


def test_what_was_told_comes_back_with_who_it_is_about_newest_first(client, asha):  # noqa: F811
    dadi = asha.add("Dadi")
    old = keep(client, ASHA, dadi, "Dadi's birthday is on 4 March", age=60)
    new = keep(client, ASHA, dadi, "Dadi prefers evenings", kind="good_time", age=1)
    got = told(asha)
    assert got.status_code == 200
    assert [(row["memory_id"], row["nickname"]) for row in got.json()] == [
        (new, "Dadi"),
        (old, "Dadi"),
    ]
    assert (
        got.json()[0]["kind"] == "good_time" and got.json()[0]["words"] == "Dadi prefers evenings"
    )
    assert got.json()[0]["person_id"] == dadi


def test_it_is_not_cut_to_the_latest_few(client, asha):  # noqa: F811
    """The chat shows only its latest messages. The list is all of them."""
    dadi = asha.add("Dadi")
    for number in range(60):
        keep(client, ASHA, dadi, f"Something about Dadi {number}", age=number)
    assert len(told(asha).json()) == 60


def test_nobody_else_sees_it(client, asha, bina):  # noqa: F811
    dadi = asha.add("Dadi")
    keep(client, ASHA, dadi, "Dadi prefers evenings")
    assert told(bina).json() == []


def test_forgetting_takes_it_off_the_list(client, asha):  # noqa: F811
    dadi = asha.add("Dadi")
    fact = keep(client, ASHA, dadi, "Dadi prefers evenings")
    assert asha("DELETE", f"/memories/{fact}").status_code == 204
    assert told(asha).json() == []


def test_someone_who_is_gone_takes_what_was_told_about_them_off_the_list(client, asha):  # noqa: F811
    dadi = asha.add("Dadi")
    keep(client, ASHA, dadi, "Dadi prefers evenings")
    asha("DELETE", f"/people/{dadi}")
    assert told(asha).json() == []


def test_a_note_you_write_is_kept_and_listed(asha):  # noqa: F811
    dadi = asha.add("Dadi")
    made = asha(
        "POST", "/memories", {"person_id": dadi, "words": "  Dadi likes calls after 5 pm  "}
    )
    assert made.status_code == 201
    assert (made.json()["nickname"], made.json()["kind"], made.json()["words"]) == (
        "Dadi",
        "written",
        "Dadi likes calls after 5 pm",
    )
    [one] = told(asha).json()
    assert one["memory_id"] == made.json()["memory_id"] and one["person_id"] == dadi


def test_the_same_note_twice_is_one_note(asha):  # noqa: F811
    dadi = asha.add("Dadi")
    for words in ("Dadi likes chai", "dadi LIKES chai"):
        asha("POST", "/memories", {"person_id": dadi, "words": words})
    assert len(told(asha).json()) == 1


def test_a_note_can_be_forgotten_like_any_other(asha):  # noqa: F811
    dadi = asha.add("Dadi")
    note = asha("POST", "/memories", {"person_id": dadi, "words": "Dadi likes chai"}).json()
    assert asha("DELETE", f"/memories/{note['memory_id']}").status_code == 204
    assert told(asha).json() == []


def test_you_cannot_write_a_note_about_someone_elses_person(asha, bina, linked):  # noqa: F811
    hers, theirs = linked
    # Bina's own ID for Asha is not one of Asha's people.
    made = asha("POST", "/memories", {"person_id": theirs, "words": "Not mine to write on"})
    assert made.status_code == 404
    assert told(asha).json() == [] and told(bina).json() == []


@pytest.mark.parametrize(
    "wrong", [{"words": "   "}, {"words": "x" * 201}, {"words": "a\x00b"}, {"words": ""}]
)
def test_what_cannot_be_written(asha, wrong):  # noqa: F811
    dadi = asha.add("Dadi")
    assert asha("POST", "/memories", {"person_id": dadi} | wrong).status_code == 422
    assert told(asha).json() == []


def test_nobody_else_sees_a_note_you_wrote(asha, bina, linked):  # noqa: F811
    hers, _ = linked
    asha("POST", "/memories", {"person_id": hers, "words": "Bina likes mangoes"})
    assert told(bina).json() == []


def test_what_you_wrote_is_never_a_reason_to_pick_a_time(client, asha):  # noqa: F811
    """A note says what it says. Only what is about hours is used to find them."""
    from app.features.memories import service

    dadi = asha.add("Dadi")
    asha("POST", "/memories", {"person_id": dadi, "words": "Dadi prefers evenings"})
    keep(client, ASHA, dadi, "Dadi prefers mornings", kind="good_time")
    keep(client, ASHA, dadi, "Dadi's birthday is 4 March", kind="note")

    async def used():
        return await service.about_times(client.app.state.voice, ASHA, UUID(dadi))

    assert [fact.words for fact in client.portal.call(used)] == ["Dadi prefers mornings"]


def test_a_note_you_wrote_and_the_same_words_told_to_the_agent_are_two_things(client, asha):  # noqa: F811
    dadi = asha.add("Dadi")
    keep(client, ASHA, dadi, "Dadi likes chai", kind="note")
    asha("POST", "/memories", {"person_id": dadi, "words": "Dadi likes chai"})
    assert sorted(row["kind"] for row in told(asha).json()) == ["note", "written"]
