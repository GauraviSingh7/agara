"""Different things in one message. The AI splits it, and code checks that nothing is lost."""

import asyncio

import pytest

from app.agent.wishes import looks_like_several, split_wishes

BOTH = "Remind me to buy milk tomorrow and ask Riya when she is free"


def split(said, *parts):
    asked = []

    class Reader:
        async def fill_in(self, form, instructions, words):
            asked.append(words)
            return dict(zip(("first", "second", "third"), [*parts, None, None], strict=False))

    return asyncio.run(split_wishes(Reader(), said)), len(asked)


def test_two_wishes_are_split():
    parts = ["Remind me to buy milk tomorrow", "and ask Riya when she is free"]
    assert split(BOTH, *parts) == (
        ["Remind me to buy milk tomorrow", "ask Riya when she is free"],
        1,
    )


@pytest.mark.parametrize(
    "parts",
    [
        [BOTH],
        ["Remind me to buy milk tomorrow"],  # Riya would be forgotten
        ["Remind me to buy milk", "tell Riya I love her"],  # nobody said that
        [BOTH, BOTH],
        [],
    ],
)
def test_an_answer_that_loses_or_adds_something_is_not_used(parts):
    assert split(BOTH, *parts)[0] == [BOTH]


@pytest.mark.parametrize(
    ("said", "parts"),
    [
        (
            "रिया वाली कॉल रद्द करो और दादी से कल बात करनी है",
            ["रिया वाली कॉल रद्द करो", "दादी से कल बात करनी है"],
        ),
        (BOTH, ["Remind me to buy milk tomorrow", "ask Riya when she is free"]),
        # The same kind on both sides, or more than one "and", is not for code to guess.
        ("Remind me to pay rent and remind me to ask Riya", None),
        ("Remind me to buy milk and eggs and ask Riya when she is free", None),
    ],
)
def test_code_splits_what_the_ai_only_marks_with_dots(said, parts):
    assert split(said, "...", "...", "...")[0] == (parts or [said])


@pytest.mark.parametrize(
    ("said", "several"),
    [
        (BOTH, True),
        ("Cancel it and set up one with Dadi on Tuesday", True),
        ("रिया वाली कॉल रद्द करो और दादी से कल बात करनी है", True),
        ("Riya likes mornings, set up a call with her", True),
        ("I want to talk to Riya and Dadi on Sunday", False),
        ("Tell Dadi I reached and ask Riya when she is free", False),
        ("Remind me to buy milk and eggs", False),
        ("thanks", False),
    ],
)
def test_most_messages_are_not_looked_at_twice(said, several):
    assert looks_like_several(said) is several
    if not several:
        assert split(said) == ([said], 0)
