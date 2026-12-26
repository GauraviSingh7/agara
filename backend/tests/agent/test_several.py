"""Who gets which words. The AI proposes, and code checks that nobody gets what was for another."""

import asyncio
from datetime import datetime
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from app.agent.several import who_gets_what
from app.voice.context import Person

NOW = datetime(2026, 12, 25, 18, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
PEOPLE = [
    Person(UUID(int=n), name, "hi-IN")
    for n, name in enumerate(["Sunita aunty", "Kabir", "Meera", "Thatha"], start=1)
]


def ask(said, *answers):
    """Each answer is a role and a part, for the people in the order they are named."""
    asked = []

    class Reader:
        async def fill_in(self, form, instructions, words):
            asked.append(instructions)
            filled = {}
            for number, (role, part) in enumerate(answers, start=1):
                filled |= {f"person_{number}_role": role, f"person_{number}_part": part}
            return filled

    parts = asyncio.run(who_gets_what(Reader(), said, PEOPLE))
    return parts and [(person.nickname, part) for person, part in parts], asked


def test_with_one_name_nothing_is_asked():
    assert ask("Tell Sunita aunty I am home") == ([], [])


def test_each_gets_their_own_words_in_any_letters():
    said = "கபீர்-கிட்ட நான் வரேன்னு சொல்லு, மீரா-கிட்ட லேட்னு சொல்லு"
    one, other = said.split(", ")
    parts, [instructions] = ask(said, ("asked", one), ("asked", other))
    assert parts == [("Kabir", one), ("Meera", other)]
    assert "person_1: Kabir; person_2: Meera" in instructions


@pytest.mark.parametrize(
    "answers",
    [
        # The parts of the two are swapped, as the AI once did.
        [("asked", "tell Thatha I am late"), ("asked", "Tell Meera I am home")],
        # It wrote something nobody said.
        [("asked", "Tell Meera I love you"), ("asked", "Tell Thatha I love you")],
        [("mentioned", None), ("mentioned", None)],
        [("nonsense", 5), (None, None)],
    ],
)
def test_an_answer_that_makes_no_sense_is_not_used(answers):
    assert ask("Tell Meera I am home and tell Thatha I am late", *answers)[0] is None


def test_what_is_left_over_is_for_the_last_one():
    said = "Tell Meera happy birthday and ask Thatha when he is free"
    parts, _ = ask(said, ("asked", "Tell Meera happy birthday"), ("asked", "when he is free"))
    assert parts == [
        ("Meera", "Tell Meera happy birthday"),
        ("Thatha", "and ask Thatha when he is free"),
    ]


def test_someone_who_only_comes_up_gets_nothing():
    said = "Tell Kabir that Meera is home"
    assert ask(said, ("asked", said), ("mentioned", None))[0] == [("Kabir", said)]
