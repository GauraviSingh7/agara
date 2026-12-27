from datetime import timedelta
from inspect import signature

import pytest

from app.features.suggestions import engine, learn
from app.features.suggestions.reasons import reasons
from app.features.suggestions.tastes import Tastes

from ..places.made_up import TODAY
from .cases import PLACES, A, B, gap

CAFE = PLACES[0]


def test_points_follow_from_what_was_picked():
    assert [A.points(k) for k in ("cafe", "meal", "film")] == [85, 45, 15]
    nobody = Tastes()
    assert (nobody.points("cafe", 60), nobody.points("cafe"), nobody.points("new")) == (60, 50, 50)
    # The appeal mark stops counting once they have been asked.
    assert A.points("meal", 60) == 45


@pytest.mark.parametrize(
    "wrong",
    [
        {"favourites": ("cafe", "meal", "film")},
        {"favourites": ("cafe", "cafe")},
        {"favourites": ("cafe",), "crossed": "cafe"},
        {"favourites": ("disco",)},
        {"needs": frozenset({"vegan"})},
        {"price_ceiling": 4},
    ],
)
def test_tastes_refuse_what_they_cannot_be(wrong):
    with pytest.raises(ValueError):
        Tastes(**wrong)


def test_three_refusals_do_not_erase_a_favourite():
    tastes, seen = A, []
    for _ in range(3):
        tastes = learn.after(tastes, "not_this_kind", "cafe", TODAY)
        seen.append(tastes.points("cafe"))
    assert seen == [72, 61, 52]
    assert tastes.paused["cafe"] == TODAY + timedelta(14)


def test_a_yes_moves_a_tenth_of_the_way_up():
    assert learn.after(A, "yes", "meal", TODAY).points("meal") == 45 + 6
    assert A.learned == {"quiet": 80}


def test_picking_again_beats_what_was_learned():
    learned = learn.after(A, "not_this_kind", "cafe", TODAY)
    again = learned.chose(("cafe",), None)
    assert (again.points("cafe"), again.paused, again.points("quiet")) == (85, {}, 80)


def test_rests():
    assert learn.rest_days("not_now", crossed_out=False) == 14
    assert learn.rest_days("not_now", crossed_out=True) == 56
    for answer in ("yes", "none_of_these", "not_this_kind", None):
        assert learn.rest_days(answer, crossed_out=False) == 56


def test_case_12_each_reads_only_their_own():
    assert reasons(A, CAFE) == ("YOU_LIKE_KIND", "QUIET")
    assert reasons(B, CAFE) == ("QUIET", "TIME_FITS")


def test_nothing_about_the_other_person_can_change_the_text():
    # The function has no way in for a second person.
    assert list(signature(reasons).parameters) == ["viewer", "place", "festival"]
    others = [A, Tastes(), Tastes(needs=frozenset({"veg", "step_free"}), price_ceiling=1)]
    seen = {}
    for other in others:
        for card in engine.suggest(PLACES, B, other, gap(), today=TODAY).cards:
            seen.setdefault(card.place.id, set()).add(reasons(B, card.place))
    assert seen and all(len(texts) == 1 for texts in seen.values())


def test_a_festival_is_a_reason():
    assert reasons(B, CAFE, "Pongal") == ("OCCASION", "QUIET")
