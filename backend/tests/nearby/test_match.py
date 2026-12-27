"""The pure rule."""

from datetime import timedelta

import h3
import pytest

from app.features.nearby.match import matches
from app.features.nearby.models import Press

from .conftest import FAR, HERE, SIX

LATER = SIX + timedelta(hours=1)


def test_two_steps_and_no_more():
    for cell in h3.grid_disk(HERE, 4):
        near = h3.grid_distance(HERE, cell) <= 2
        assert matches(Press(LATER, cell=HERE), Press(LATER, cell=cell), SIX) is near


@pytest.mark.parametrize(
    "mine, theirs",
    [
        (Press(LATER, cell=HERE), None),
        (Press(LATER, cell=HERE), Press(LATER)),
        (Press(LATER), Press(LATER)),
        (Press(LATER, cell=HERE), Press(SIX, cell=HERE)),
        (Press(SIX, cell=HERE), Press(LATER, cell=HERE)),
        (Press(LATER, cell=HERE), Press(LATER, cell=FAR)),
        (Press(LATER, cell="nonsense"), Press(LATER, cell=HERE)),
    ],
)
def test_not_a_match(mine, theirs):
    assert matches(mine, theirs, SIX) is False
