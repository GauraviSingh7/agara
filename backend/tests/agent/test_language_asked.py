""" "Tell Riya in Punjabi": the language their words should arrive in, just this once."""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.agent.language_asked import is_only_a_language, language_asked
from app.agent.understand import understand
from app.voice.context import Person
from app.voice.languages import NAMES

ENGLISH = (
    "English Hindi Bengali Gujarati Kannada Malayalam Marathi Odia Punjabi Tamil Telugu"
).split()
CODES = "en hi bn gu kn ml mr od pa ta te".split()
# "In" each language, as somebody writes it in their own.
OWN = json.loads(Path(__file__).with_name("in_each_language.json").read_text(encoding="utf-8"))
ALL_WAYS = [
    (f"{code}-IN", phrase)
    for phrases in OWN.values()
    for code, phrase in zip(CODES, phrases, strict=True)
]


def test_every_language_can_be_asked_for():
    assert {f"{code}-IN" for code in CODES} == set(NAMES)


@pytest.mark.parametrize(("name", "code"), zip(ENGLISH, CODES, strict=True))
def test_in_english_letters(name, code):
    words = "I want to call her"
    for said in (
        f"tell Gauravi in {name} that {words}",
        f"In {name.lower()}, tell Gauravi {words}",
        f"Gauravi ko {name} mein bolo ki {words}",
    ):
        assert language_asked(said, words) == (f"{code}-IN", words), said


@pytest.mark.parametrize(("language", "phrase"), ALL_WAYS)
def test_in_every_alphabet(language, phrase):
    assert language_asked(f"Riya {phrase} xyz", "xyz") == (language, "xyz")


@pytest.mark.parametrize(
    ("said", "words", "left"),
    [
        # The AI leaves it at either end of the words now and then.
        ("tell Riya I'm late in Tamil", "I'm late in Tamil", "I'm late"),
        ("tell Riya I'm late in Tamil.", "I'm late in Tamil.", "I'm late."),
        ("tell Riya in Tamil that I'm late", "in Tamil that I'm late", "I'm late"),
        ("रिया को बोलो तमिल में कि मैं लेट हूँ", "तमिल में कि मैं लेट हूँ", "मैं लेट हूँ"),
    ],
)
def test_it_is_not_passed_on(said, words, left):
    assert language_asked(said, words) == ("ta-IN", left)


@pytest.mark.parametrize(
    ("said", "words"),
    [
        ("Tell Riya I passed in Hindi", "I passed in Hindi"),
        ("Tell Riya she sings well in Tamil", "she sings well in Tamil"),
        ("Tell Riya the film in Hindi was great", "the film in Hindi was great"),
        ("Tell Riya I am in Tamil Nadu", "I am in Tamil Nadu"),
        ("I'm in Hindi class, tell Riya I'll call later", "I'll call later"),
        ("Meet Riya in Punjabi Bagh", None),
        ("Tell Riya the Punjabi food was great", "the Punjabi food was great"),
        ("I want to talk to Riya", None),
    ],
)
def test_what_only_sounds_like_it(said, words):
    assert language_asked(said, words) == (None, words)


@pytest.mark.parametrize(
    "said",
    [
        "in Punjabi",
        "no, send it in Punjabi please",
        "Punjabi mein bhejo",
        "ਪੰਜਾਬੀ ਵਿੱਚ ਭੇਜੋ",
        "पंजाबीत पाठवा",
    ],
)
def test_the_language_on_its_own(said):
    assert is_only_a_language(said) == "pa-IN"


def test_more_than_the_language():
    assert is_only_a_language("tell Riya in Punjabi I'm late") is None
    assert is_only_a_language("send it") is None


def test_the_words_are_read_without_the_language():
    """With "in Punjabi" in the sentence, Sarvam often leaves the words to send out of its form."""

    class Forgets:
        async def fill_in(self, form, instructions, said):
            words = None if "Punjabi" in said else "I'm late"
            return {"intent": "send_thought", "name_said": "Riya", "person": "Riya"} | {
                "words_to_send": words
            }

    now = datetime(2026, 12, 25, 11, tzinfo=ZoneInfo("Asia/Kolkata"))
    riya = Person(UUID(int=1), "Riya", "en-IN")
    got = asyncio.run(understand(Forgets(), "tell Riya in Punjabi that I'm late", [riya], now))
    assert (got.words_to_send, got.language) == ("I'm late", "pa-IN")
