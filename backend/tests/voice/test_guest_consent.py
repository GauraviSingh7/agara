"""A guest says yes before anything is kept, and can take it all back."""

import asyncio
from dataclasses import replace
from datetime import timedelta
from uuid import uuid4

import pytest

from app.features.thoughts import service as thoughts

from ..conftest import NANI, OM, WEBM, send
from .test_guest import answer, link  # noqa: F401  (link: fixture)


def files_of(tmp_path):
    return sorted(str(p.relative_to(tmp_path)) for p in tmp_path.rglob("*") if p.is_file())


def test_nothing_is_kept_without_a_yes(om, guest, link, tmp_path, speech):  # noqa: F811
    before, heard = files_of(tmp_path), len(speech.calls)
    assert answer(guest, link, agrees="false").status_code == 422
    without = {"kind": "text", "client_id": str(uuid4()), "words": "hi"}
    refused = guest.post(f"/v1/guest/{link}/reply", data=without)
    assert refused.status_code == 422 and "say yes" in refused.json()["detail"]
    assert len(om.get("/v1/thoughts").json()) == 1
    assert files_of(tmp_path) == before and len(speech.calls) == heard


def test_when_she_agreed_is_kept_with_the_answer(guest, link, context):  # noqa: F811
    answer(guest, link)
    agreed = {row.from_side: row.agreed_at for row in context.thoughts.rows.values()}
    assert agreed["them"] and agreed["me"] is None


def test_deleting_leaves_nothing_of_the_answer_and_all_of_the_rest(
    om,
    riya,
    guest,
    link,  # noqa: F811
    tmp_path,
    context,
):
    of_riya = send(riya, person=NANI).json()["id"]
    before = files_of(tmp_path)
    answer(guest, link)
    answer(guest, link, "text", None, words="ठीक है")
    assert len(files_of(tmp_path)) > len(before)

    assert guest.delete(f"/v1/guest/{link}/reply").status_code == 204
    [letter] = om.get("/v1/thoughts").json()
    assert letter["from_side"] == "me" and files_of(tmp_path) == before
    assert of_riya in {str(key) for key in context.thoughts.rows}
    assert not guest.get(f"/v1/guest/{link}").json()["replied"]
    # A second tap is fine.
    assert guest.delete(f"/v1/guest/{link}/reply").status_code == 204


def test_a_voice_that_om_still_has_open_stops_playing(om, guest, link):  # noqa: F811
    answer(guest, link)
    url = om.get("/v1/thoughts").json()[0]["voice_url"]
    assert om.get(url).content == WEBM
    guest.delete(f"/v1/guest/{link}/reply")
    assert om.get(url).status_code == 404


@pytest.mark.parametrize("closed_by", ["expires_at", "revoked_at"])
def test_a_closed_letter_can_still_be_taken_back(
    om,
    guest,
    link,  # noqa: F811
    context,
    closed_by,
):
    answer(guest, link)
    [key] = context.guest_links.rows
    row = context.guest_links.rows[key]
    context.guest_links.rows[key] = replace(row, **{closed_by: row.created_at - timedelta(days=1)})
    assert guest.get(f"/v1/guest/{link}").status_code == 410
    assert guest.delete(f"/v1/guest/{link}/reply").status_code == 204
    assert len(om.get("/v1/thoughts").json()) == 1


def test_a_guessed_link_deletes_nothing(guest, link):  # noqa: F811
    assert guest.delete("/v1/guest/wrong/reply").status_code == 404


def test_deleting_does_not_give_a_link_more_answers(guest, link):  # noqa: F811
    # Each answer costs money, so a link that got around cannot be used without end.
    for _ in range(2):
        assert answer(guest, link).status_code == 201
        guest.delete(f"/v1/guest/{link}/reply")
    assert answer(guest, link).status_code == 429


def test_a_resend_does_not_use_up_an_answer(guest, link):  # noqa: F811
    same = str(uuid4())
    for _ in range(3):
        assert answer(guest, link, client_id=same).status_code == 201
    assert answer(guest, link).status_code == 201


def test_deleted_while_its_words_were_being_written(om, context, speech, tmp_path):
    """Sarvam takes seconds. What it brings back must not outlive the answer."""
    before = files_of(tmp_path)
    send(om, "text", None, words="hello")
    [row] = context.thoughts.rows.values()
    context.thoughts.rows[row.id] = replace(row, words_state="pending", read_aloud_path=None)
    speak = speech.speak

    async def deleted_meanwhile(text, language):
        await thoughts.delete(context, context.thoughts.rows[row.id])
        return await speak(text, language)

    speech.speak = deleted_meanwhile
    asyncio.run(thoughts.write_words(context, OM, row.id))
    assert files_of(tmp_path) == before and context.thoughts.rows == {}


def test_when_the_files_cannot_be_deleted_she_can_try_again(guest, link, context):  # noqa: F811
    answer(guest, link)
    delete_folder = context.files.delete_folder

    async def down(folder):
        raise TimeoutError

    context.files.delete_folder = down
    with pytest.raises(TimeoutError):
        guest.delete(f"/v1/guest/{link}/reply")
    assert guest.get(f"/v1/guest/{link}").json()["replied"]
    context.files.delete_folder = delete_folder
    assert guest.delete(f"/v1/guest/{link}/reply").status_code == 204
