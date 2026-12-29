""" "Tell Riya in Punjabi": from the words in the chat to what the other person gets."""

import pytest

from app.voice.languages import NAMES

WORDS = "I want to call you"


def heard_by(client) -> dict:
    """The thought at the end of someone's chat, on its own or with a question."""
    card = client.get("/v1/chat/messages").json()[-1]["card"]
    return card["thought"]


@pytest.mark.parametrize("language", [code for code in NAMES if code != "en-IN"])
@pytest.mark.parametrize("intent", ["send_thought", "find_moment"])
def test_it_arrives_in_the_language_asked_for(om, riya, plan, yes, language, intent):
    names = dict(
        zip(
            ["hi", "bn", "gu", "kn", "ml", "mr", "od", "pa", "ta", "te"],
            "Hindi Bengali Gujarati Kannada Malayalam Marathi Odia Punjabi Tamil Telugu".split(),
            strict=True,
        )
    )
    said = f"tell Riya in {names[language[:2]]} that {WORDS}"
    card = plan(om, said, intent=intent, words_to_send=WORDS)
    assert (card["card"]["language"], card["card"]["is_language_asked"]) == (language, True)
    yes(om, card, WORDS)
    thought = heard_by(riya)
    assert thought["listener_language"] == language
    assert thought["translation"] == f"[{language}] {WORDS}"


def test_without_one_it_is_the_language_kept_for_them(om, riya, plan, yes):
    card = plan(om, f"tell Riya that {WORDS}", intent="send_thought", words_to_send=WORDS)
    assert (card["card"]["language"], card["card"]["is_language_asked"]) == ("en-IN", False)
    yes(om, card, WORDS)
    assert heard_by(riya)["listener_language"] == "en-IN"


def test_it_can_be_asked_for_once_the_plan_is_there(om, riya, plan, yes, say):
    plan(om, f"tell Riya that {WORDS}", intent="send_thought", words_to_send=WORDS)
    card = say(om, "no, send it in Punjabi").json()[1]
    assert card["card"]["words_to_send"] == WORDS and card["card"]["language"] == "pa-IN"
    # A typed yes sends it just the same.
    say(om, "yes")
    assert heard_by(riya)["translation"] == f"[pa-IN] {WORDS}"


def test_the_page_of_someone_with_no_app_stays_in_their_own(om, guest, plan, yes):
    card = plan(
        om, f"tell Dadi in Punjabi that {WORDS}", "Dadi", intent="send_thought", words_to_send=WORDS
    )
    done = yes(om, card, WORDS).json()["card"]
    link = om.post(f"/v1/thoughts/{done['thought_id']}/link").json()["url"]
    token = link.rsplit("/", 1)[-1]
    seen = guest.get(f"/v1/guest/{token}").json()
    assert (seen["listener_language"], seen["page_language"]) == ("pa-IN", "hi-IN")
    assert 'lang="hi"' in guest.get(f"/g/{token}").text
