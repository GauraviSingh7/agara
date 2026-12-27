"""Someone saved in Hindi letters, asked for in English ones."""

from dataclasses import replace

from ..conftest import DADI, OM
from .conftest import RIYA_FRIEND


def test_two_people_are_asked_for_when_one_is_saved_in_hindi(om, say, circles):
    circles[OM] = [replace(DADI, nickname="दादी"), RIYA_FRIEND]
    words = "I want to talk to Riya at 5 pm tomorrow and Dadi on Sunday"

    answers = say(om, words).json()[1:]

    assert [answer["card"]["nickname"] for answer in answers] == ["Riya", "दादी"]
