"""The design's twelve worked cases, then the rules around them.

Changed where the contract or the places rules differ from the design:
- No travel times. Half an hour each way is allowed and there are no trip penalties, so case 7 is
  now about an area one of them did not choose, and the park stays at 72 (the design had 68).
- rules.usable needs steps to have been checked, so "step_free unknown" would hide the park from
  everyone. In the made-up data it has steps ("no"). Unknown is tried with vegetarian instead.
"""

from dataclasses import replace
from datetime import timedelta

import pytest

from app.features.places.data import load
from app.features.places.hours import read_week
from app.features.suggestions import engine, learn

from ..places.made_up import TODAY, made_up
from .cases import PARK, PLACES, A, B, at, gap, place


def cards(one=A, two=B, windows=None, places=PLACES, today=TODAY, **more):
    found = engine.suggest(places, one, two, windows or gap(), today=today, **more)
    return [(c.place.id, c.score) for c in found.cards]


PLAIN = [("park-1", 72), ("meal-2", 58), ("cafe-1", 54)]
WITHOUT_PARK = [("meal-2", 58), ("cafe-1", 54), ("show-1", 48)]


def test_case_1_nothing_special():
    assert cards() == PLAIN
    found = engine.suggest(PLACES, A, B, gap(), today=TODAY)
    # film-1 and market-1 are below the floor, old-1 is stale.
    assert found.removed == 3
    assert [(c.lower, c.higher) for c in found.cards] == [(71, 77), (53, 71), (47, 77)]


def test_case_2_a_need_of_the_other_that_the_cards_already_meet():
    assert cards(two=replace(B, needs=frozenset({"veg"}))) == PLAIN


def test_case_3_no_steps():
    assert cards(one=replace(A, needs=frozenset({"step_free"}))) == WITHOUT_PARK


def test_unknown_never_meets_a_need():
    park = place("park-1", "park_walk", ("quiet", "outdoors"), veg="unknown")
    vegetarian = replace(B, needs=frozenset({"veg"}))
    assert cards(places=[park])
    assert cards(two=vegetarian, places=[park]) == []


def test_case_4_two_hours_are_not_enough():
    assert cards(windows=gap(18, (20, 0))) == []


def test_case_5_the_lower_price_ceiling_and_no_loosening():
    assert cards(two=replace(B, price_ceiling=1)) == [("park-1", 72), ("temple-1", 48)]


def test_case_6_shown_lately():
    before = TODAY - timedelta(days=20)
    history = engine.History(
        {"park-1": engine.Shown(before, 56), "cafe-1": engine.Shown(before, 14)}
    )
    assert cards(history=history) == WITHOUT_PARK


def test_case_7_an_area_one_of_them_did_not_choose():
    moved = [replace(p, area="Jayanagar") if p.id == "meal-2" else p for p in PLACES]
    picky = replace(A, areas=frozenset({"Indiranagar"}))
    assert cards(one=picky, places=moved) == [("park-1", 72), ("meal-1", 56), ("cafe-1", 54)]
    # It must be in both people's areas, and no choice means anywhere.
    assert cards(one=picky, two=replace(B, areas=frozenset({"jayanagar"})), places=moved) == []


def test_case_8_a_festival_cannot_push_out_better_fits():
    pongal = {TODAY: "Pongal"}
    assert cards(festivals=pongal) == PLAIN
    temple = [p for p in PLACES if p.id == "temple-1"]
    assert cards(places=temple) == [("temple-1", 48)]
    assert cards(places=temple, festivals=pongal) == [("temple-1", 53)]


def test_case_9_not_this_kind_rests_then_returns_gently():
    after = learn.after(A, "not_this_kind", "park_walk", TODAY)
    assert after.points("park_walk") == 72
    assert cards(one=after, windows=gap(days=7), today=TODAY + timedelta(7)) == WITHOUT_PARK
    assert cards(one=after, windows=gap(days=14), today=TODAY + timedelta(14)) == WITHOUT_PARK
    back = cards(one=after, windows=gap(days=15), today=TODAY + timedelta(15))
    assert back == [("park-1", 70), ("meal-2", 58), ("cafe-1", 54)]


@pytest.mark.parametrize("answer", ["not_now", "none_of_these"])
def test_case_10_timing_is_not_taste(answer):
    assert learn.after(A, answer, "park_walk", TODAY) == A


# Case 12, the reasons, is in test_tastes_learn_reasons.py.


def test_case_11_a_tie_goes_to_the_id_and_one_card_for_each_kind():
    twins = [place(i, "cafe", ("quiet", "lively")) for i in ("cafe-9", "cafe-8")]
    assert [i for i, _ in cards(places=twins)] == ["cafe-8"]


def test_the_kind_shown_longest_ago_wins_a_tie():
    two = [place("a-show", "museum_or_show", ("quiet",)), place("b-old", "heritage", ("quiet",))]
    history = engine.History(kinds={"museum_or_show": TODAY, "heritage": TODAY - timedelta(30)})
    assert [i for i, _ in cards(places=two, history=history)] == ["b-old", "a-show"]


def test_scores_are_whole_and_round_as_the_design_did():
    assert [engine.nearest(n, 4) for n in (290, 230, 226, 218, 278)] == [72, 58, 56, 54, 70]


def test_no_real_place_is_usable_so_there_is_no_set():
    assert cards(places=load()) == []


def test_a_place_that_opens_after_they_could_arrive():
    late = place("late", "cafe", ("quiet",), hours="daily 17:45-22")
    assert engine.first_start(late, gap()) == at(17, 45)


def test_opening_after_midnight_and_a_free_time_across_two_days():
    night = place("night", "cafe", (), hours="daily 18-02", visit=60)
    early = place("early", "cafe", (), hours="daily 07-09", visit=60)
    overnight = [engine.Window(at(23), at(9, 0, days=1))]
    assert engine.first_start(night, overnight) == at(23, 30)
    assert engine.first_start(early, overnight) == at(7, 0, days=1)


def test_an_unrecorded_visit_counts_as_ninety_minutes():
    unsure = made_up("unsure", hours=read_week("daily 10-20"))
    assert engine.first_start(unsure, gap(16, (18, 30))) == at(16, 30)
    assert engine.first_start(unsure, gap(16, (18, 29))) is None


def test_every_place_gets_a_time_it_is_open():
    morning = place("morning", "cafe", (), hours="daily 09-12", visit=60)
    evening = place("evening", "meal", (), hours="daily 18-22", visit=60)
    day = [engine.Window(at(8), at(21))]
    found = engine.offer_times([PARK, morning, evening], day)
    assert len(found) == 3 and [s for s, _ in found] == sorted(s for s, _ in found)
    assert {i for _, ids in found for i in ids} == {"park-1", "morning", "evening"}
    by_id = {p.id: p for p in (PARK, morning, evening)}
    assert all(engine.open_at(by_id[i], start) for start, ids in found for i in ids)


def test_the_same_input_gives_the_same_answer_in_any_order():
    assert cards(places=PLACES[::-1]) == cards()
    assert cards(one=B, two=A) == cards()
