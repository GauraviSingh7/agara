"""The checks around the AI. How well it understands is measured by app.agent.check_phrases."""

import asyncio
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from app.agent.relatives import are_different
from app.agent.several import also_asked, for_each
from app.agent.understand import Request, understand
from app.features.moments.models import Place
from app.voice.context import Person

from ..conftest import DADI, NANI
from ..fakes import FakeReader

NOW = datetime(2026, 12, 25, 18, 0, tzinfo=ZoneInfo("Asia/Kolkata"))
RIYA = Person(NANI.id, "Riya", "en-IN")
OTHER_RIYA = Person(DADI.id, "riya", "en-IN")


def read(said="Riya se baat karni hai", people=(DADI, RIYA), earlier=None, voice_id=None, **filled):
    reader = FakeReader()
    reader.filled = {"name_said": "Riya", "person": "Riya"} | filled
    request = asyncio.run(understand(reader, said, list(people), NOW, earlier, voice_id))
    return request, reader


def test_a_full_request():
    request, _ = read(minutes=30, by="video", day="sunday", part="evening")
    assert request.person_id == RIYA.id
    assert (request.minutes, request.by) == (30, "video")
    assert (request.when.day, request.when.part) == ("sunday", "evening")


@pytest.mark.parametrize(
    "people, filled",
    [
        ((DADI, RIYA), {"name_said": None}),  # the AI picked someone nobody named
        ((DADI, RIYA), {"person": "nobody"}),
        ((DADI, RIYA), {"person": "Rahul"}),
        ((RIYA, OTHER_RIYA), {}),  # which one?
        ((DADI, RIYA), {"name_said": "दादाजी", "person": "Dadi"}),
    ],
)
def test_a_person_is_never_guessed(people, filled):
    request, _ = read(people=people, **filled)
    assert request.person_id is None


def test_relatives_that_differ_by_one_sound():
    assert are_different("Dada ji", "Dadi") and are_different("नानी", "Nana")
    assert not are_different("दादीजी", "Dadi") and not are_different("Granny", "Dadi")


@pytest.mark.parametrize(
    "words, sent",
    [
        ("I'm home, all fine", "I'm home, all fine"),
        ("I'm home and I love you", None),  # nobody said that
        ("", None),
    ],
)
def test_nothing_the_ai_adds_is_ever_sent(words, sent):
    request, _ = read("Tell Riya: I'm home, all fine!", intent="send_thought", words_to_send=words)
    assert request.words_to_send == sent


def test_hindi_words_are_compared_whole():
    said = "रिया को बोलो कि मैं ठीक हूँ।"
    assert read(said, words_to_send="मैं ठीक हूँ")[0].words_to_send == "मैं ठीक हूँ"
    assert read(said, words_to_send="मैं ठीक नहीं हूँ")[0].words_to_send is None


@pytest.mark.parametrize(
    "said, day",
    [
        ("Riya se kal baat karni hai", "tomorrow"),
        ("रिया से परसों बात करनी है", "day_after_tomorrow"),
        ("aaj ya kal, jab bhi", "today"),  # two days were named, so the AI's choice stands
        ("ನಾಳೆ", "tomorrow"),
        ("یکم", "today"),  # a word we don't know, so the AI's choice stands
    ],
)
def test_near_days_are_settled_by_the_word_itself(said, day):
    assert read(said, day="today")[0].when.day == day


def test_a_day_only_belongs_to_a_time_to_talk():
    assert read("Call Riya now", intent="start_now", day="today")[0].when.day == "any"


def test_values_that_make_no_sense_are_left_out():
    request, _ = read(
        intent="book_flight", minutes=9000, by="fax", day="someday", at="25:00", date="2030-01-01"
    )
    assert request.intent == "something_else" and request.minutes is None and request.by is None
    request, _ = read(minutes=True, day="someday", at="25:00", date="2030-01-01")
    assert request.minutes is None and request.when.day == "any"
    assert request.when.at is None and request.when.on is None


def test_a_limit_is_not_also_a_start():
    when = read(at="11:00", before="11:00", date="2026-12-28")[0].when
    assert (when.at, when.before, when.on) == (None, time(11), date(2026, 12, 28))


def test_a_follow_up_keeps_the_first_voice_note():
    first = Request(person_id=RIYA.id, name_said="Riya", voice_id=DADI.id)
    request, reader = read("no, Sunday", (DADI, RIYA), first, NANI.id, is_new_request=False)
    assert request.voice_id == DADI.id
    assert '"person": "Riya"' in reader.asked[0] and "<new_words>no, Sunday" in reader.asked[0]
    # A request of its own goes with its own note.
    assert read("Call Riya", (DADI, RIYA), first, NANI.id)[0].voice_id == NANI.id


def test_what_was_said_for_one_person_never_goes_to_another():
    """Found by hand: Dadi's letter held the note, and the news, that were meant for Riya."""
    for_riya = Request(
        person_id=RIYA.id, name_said="Riya", voice_id=DADI.id, words_to_send="I got the job"
    )
    # The AI takes a new request for a change to the first one, and copies its words.
    wrong = {"name_said": "Dadi", "person": "Dadi", "words_to_send": "I got the job"}
    request, _ = read(
        "Dadi se baat karni hai", (DADI, RIYA), for_riya, NANI.id, is_new_request=False, **wrong
    )
    assert request.person_id == DADI.id
    assert request.voice_id == NANI.id and request.words_to_send is None
    # Typed, so there is no note of its own to send.
    typed, _ = read("no, Dadi", (DADI, RIYA), for_riya, is_new_request=False, **wrong)
    assert typed.voice_id is None


def test_a_name_that_was_missing_can_be_added():
    nobody_yet = Request(voice_id=DADI.id, words_to_send="I got the job")
    request, _ = read("Riya", earlier=nobody_yet, is_new_request=False)
    assert (request.person_id, request.voice_id) == (RIYA.id, DADI.id)


@pytest.mark.parametrize(
    "said, picked, day, not_days",
    [
        ("Not Monday or Tuesday, any other day with Riya", "monday", "any", "monday tuesday"),
        ("Riya se Sunday chhod ke kisi bhi din", "any", "any", "sunday"),
        ("Any day but Friday with Riya", "friday", "any", "friday"),
        ("रिया से सोमवार को नहीं, मंगलवार को बात करनी है", "tuesday", "tuesday", "monday"),
        ("kal nahi, Riya se parso baat", "tomorrow", "any", "tomorrow"),
        ("nahi, Monday ko Riya se", "monday", "monday", ""),
        ("Riya on Monday, not for long", "monday", "monday", ""),
    ],
)
def test_days_they_rule_out(said, picked, day, not_days):
    # The AI can only name one day, and may pick the one they don't want.
    when = read(said, day=picked)[0].when
    assert (when.day, " ".join(when.not_days)) == (day, not_days)


@pytest.mark.parametrize(
    "said, filled, left_out, day",
    [
        ("Talk to Riya tomorrow and Dadi on Sunday", {}, "Dadi", "tomorrow"),
        ("Riya se Monday aur Dadi se Sunday ko baat karni hai", {}, "Dadi", "monday"),
        ("A call with Riya and Dadi on Sunday", {}, "Dadi", "sunday"),
        ("Talk to Riya and me on Sunday", {}, None, "sunday"),
        ("Talk to Riya on Sunday about Dadi's birthday", {}, None, "sunday"),
        ("Talk to Riya on Sunday about me and Dadi's birthday", {}, None, "sunday"),
        (
            "Riya on Sunday, and tell her Nana and Dadi came",
            {"words_to_send": "Nana and Dadi came"},
            None,
            "sunday",
        ),
    ],
)
def test_a_second_person_and_whose_day_it_is(said, filled, left_out, day):
    request, _ = read(said, day="sunday", **filled)
    assert (request.left_out, request.when.day) == (left_out, day)


@pytest.mark.parametrize(
    "said, again",
    [
        ("Talk to Riya every Sunday", True),
        ("Riya se har roz baat karni hai", True),
        ("रिया से हर रविवार बात करनी है", True),
        ("Riya se roz baat karni hai", True),
        ("Call Riya on Sunday, everyone is home", False),
        ("Is shahar din mein aana hai, Riya se baat", False),
    ],
)
def test_again_and_again_is_seen_in_their_words(said, again):
    request = read(said)[0]
    assert (request.is_only_once or request.repeats is not None) is again
    # Every week can be done, and every day can't.
    assert request.is_only_once is (again and "roz" in said)


def test_a_change_keeps_that_it_was_for_every_week():
    first, _ = read("Talk to Riya every week, and Dadi")
    changed, _ = read("no, Sunday", earlier=first, day="sunday", is_new_request=False)
    assert (first.left_out, changed.left_out, changed.repeats) == ("Dadi", None, "weekly")


@pytest.mark.parametrize(
    "said, part, hours",
    [
        ("Between 4 and 6 tomorrow with Riya", "any", "16:00 18:00"),
        ("Riya se kal 5 se 7 ke beech", "any", "17:00 19:00"),
        ("रिया से 5 से 7 बजे के बीच", "any", "17:00 19:00"),
        ("Riya 9 to 11 tomorrow", "any", "09:00 11:00"),
        ("Riya 9 to 10 in the evening", "evening", "21:00 22:00"),
        ("Riya 8 to 10 in the morning", "morning", "08:00 10:00"),
        ("Riya from 10 to 2 pm", "any", "10:00 14:00"),
        ("Riya 11 am to 1 pm", "any", "11:00 13:00"),
        ("Riya 4:30-6 pm", "any", "16:30 18:00"),
        ("Riya 16:00 to 18:00", "any", "16:00 18:00"),
        ("Talk to Riya for 10 to 15 minutes", "any", None),
        ("Riya between 2 and 5 January", "any", None),
        ("Riya on 2027-01-05", "any", None),
    ],
)
def test_hours_with_two_ends(said, part, hours):
    when = read(said, at="16:00" if hours else None, part=part)[0].when
    found = f"{when.after:%H:%M} {when.before:%H:%M}" if when.after else None
    assert found == hours and when.at is None


@pytest.mark.parametrize(
    "said, first, last",
    [
        ("Riya se first week of January mein baat", date(2027, 1, 1), date(2027, 1, 7)),
        ("Riya se February ke doosre hafte mein baat", date(2027, 2, 8), date(2027, 2, 14)),
        ("Riya, the last week of January", date(2027, 1, 25), date(2027, 1, 31)),
        ("रिया से जनवरी के आख़िरी हफ़्ते में बात", date(2027, 1, 25), date(2027, 1, 31)),
        # Part of it is over.
        ("Riya in the fourth week of December", date(2026, 12, 25), date(2026, 12, 28)),
        ("Riya se is hafte baat", None, None),
        ("Riya in the first week of July", None, None),  # too far ahead
        ("Riya in the first week of school", None, None),
    ],
)
def test_a_week_of_a_month(said, first, last):
    when = read(said, day="this_week")[0].when
    assert (when.on, when.until) == (first, last)
    assert when.day == ("any" if first else "this_week")


@pytest.mark.parametrize(
    "said, filled, day",
    [
        ("I miss Riya", {}, "any"),
        ("Riya this evening", {"part": "evening"}, "today"),
        ("Riya in the evening", {"part": "evening"}, "today"),
        ("I'm free now, Riya", {}, "today"),
        ("இன்று Riya", {}, "today"),
    ],
)
def test_today_is_not_added(said, filled, day):
    assert read(said, day="today", **filled)[0].when.day == day


@pytest.mark.parametrize(
    "said, part, after",
    [
        ("Riya se shaam ko, 6 baje ke baad", "evening", time(18)),
        ("रिया से 10 बजे के बाद", "morning", time(10)),
        ("Riya after 6 on Sunday", "any", time(18)),
        ("Riya after 2 days", "any", None),
    ],
)
def test_a_limit_the_ai_skipped(said, part, after):
    when = read(said, part=part)[0].when
    assert (when.after, when.at) == (after, None)


def test_what_someone_likes_is_no_request():
    assert read("Riya prefers evenings")[0].intent == "something_else"
    assert read("Riya likes evenings, so talk on Sunday")[0].intent == "find_moment"
    assert read("Riya ko subah baat karna pasand hai")[0].intent == "something_else"
    assert read("रिया को शाम पसंद है, रविवार को बात करनी है")[0].intent == "find_moment"


@pytest.mark.parametrize(
    "said, part, at",
    [
        ("Riya every Sunday at 6", "any", time(18)),
        ("Riya at 9:30 tomorrow", "any", time(9, 30)),
        ("Riya at 8 in the morning", "morning", time(8)),
        ("Riya at 11 am", "any", time(11)),
        ("Riya at 5pm", "any", time(17)),
        ("Riya se 5 baje", "any", time(17)),
        ("रिया से 10 बजे के बाद", "any", None),
        ("Riya at 2nd cross road", "any", None),
        ("Riya at home", "any", None),
    ],
)
def test_an_hour_the_ai_skipped(said, part, at):
    assert read(said, part=part)[0].when.at == at


def test_a_change_leaves_the_rest_of_the_time_as_it_was():
    first, _ = read("Riya in the first week of January, not Monday")
    same = {"date": "2027-01-01", "is_new_request": False}
    when = read("in the evening", earlier=first, part="evening", **same)[0].when
    assert (when.until, when.not_days, when.part) == (date(2027, 1, 7), ("monday",), "evening")
    # Another day takes the place of all that.
    when = read("no, Sunday", earlier=first, day="sunday", is_new_request=False)[0].when
    assert (when.day, when.until, when.not_days) == ("sunday", None, ())

    today, _ = read("Riya today", day="today")
    longer = read("30 minutes", earlier=today, day="today", minutes=30, is_new_request=False)[0]
    assert (longer.when.day, longer.minutes) == ("today", 30)


def test_an_hour_in_the_words_for_them_is_not_when_to_talk():
    said = "Tell Riya dinner is at 8, and I want to talk on Sunday"
    when = read(said, day="sunday", words_to_send="dinner is at 8")[0].when
    assert (when.day, when.at) == ("sunday", None)


def test_how_often_is_what_they_said_last():
    first, _ = read("Riya every Sunday", day="sunday")
    kept, _ = read("at 6 pm", earlier=first, day="sunday", at="18:00", is_new_request=False)
    assert (kept.repeats, kept.is_only_once) == ("weekly", False)
    daily, _ = read("no, every day", earlier=first, is_new_request=False)
    assert (daily.repeats, daily.is_only_once) == (None, True)


@pytest.mark.parametrize(
    ("said", "picked", "day", "not_days"),
    [
        ("sorry, not tomorrow, Monday", "monday", "monday", ("tomorrow",)),
        ("not Monday, Tuesday", "any", "any", ("monday", "tuesday")),
        ("not Monday or Tuesday", "tuesday", "any", ("monday", "tuesday")),
    ],
)
def test_the_day_after_a_no_can_be_the_one_they_want(said, picked, day, not_days):
    when = read(f"{said}, Riya", day=picked)[0].when
    assert (when.day, when.not_days) == (day, not_days)


@pytest.mark.parametrize(
    ("said", "first", "last"),
    [
        ("Riya next month", date(2027, 1, 1), date(2027, 1, 31)),
        ("Riya se January mein baat", date(2027, 1, 1), date(2027, 1, 31)),
        ("रिया से अगले महीने बात", date(2027, 1, 1), date(2027, 1, 31)),
        ("Riya at the end of January", date(2027, 1, 22), date(2027, 1, 31)),
        ("Riya in early February", date(2027, 2, 1), date(2027, 2, 10)),
        ("Riya sometime this month", date(2026, 12, 25), date(2026, 12, 31)),
        ("Riya in July", None, None),  # too far ahead
        ("Riya on 5 January", None, None),
        ("Riya may be free", None, None),
    ],
)
def test_a_whole_month(said, first, last):
    when = read(said)[0].when
    assert (when.on, when.until) == (first, last)


def test_her_is_the_last_person_even_if_the_ai_does_not_say_so():
    reader = FakeReader()
    reader.filled = {"intent": "send_thought", "name_said": "her", "person": "nobody"}
    said = "tell her I miss her"
    request = asyncio.run(understand(reader, said, [DADI, RIYA], NOW, last_person=DADI))
    assert request.person_id == DADI.id


@pytest.mark.parametrize(
    ("said", "after", "before"),
    [
        ("Riya se lunch ke baad", time(14), None),
        ("Riya after dinner", time(20, 30), None),
        ("Riya before lunch", None, time(12, 30)),
        ("रिया से ऑफिस के बाद बात", time(18, 30), None),
        ("Riya about lunch", None, None),
    ],
)
def test_around_a_meal(said, after, before):
    # The AI makes an afternoon of it, and offered noon for "after lunch".
    when = read(said, part="afternoon")[0].when
    assert (when.after, when.before) == (after, before)


@pytest.mark.parametrize(
    ("said", "words"),
    [
        (
            "Ask Riya if she wants to watch a movie on Saturday",
            "if she wants to watch a movie on Saturday",
        ),
        ("ask Riya how the exam went", "how the exam went"),
        ("Ask Riya if she is free on Saturday", None),
        ("ask Riya what time suits her", None),
        ("Riya on Saturday", None),
    ],
)
def test_a_question_for_someone_is_passed_on(said, words):
    request, _ = read(said, day="saturday")
    assert request.intent == ("send_thought" if words else "find_moment")
    assert request.words_to_send == words


def test_a_part_of_the_day_the_ai_skipped_and_a_date_it_said_twice():
    assert read("Riya ko shaam ko phone karna hai")[0].when.part == "evening"
    assert read("Riya morning or evening")[0].when.part == "any"
    when = read("Riya on the 27th", date="2026-12-27", day="day_after_tomorrow")[0].when
    assert (when.on, when.day) == (date(2026, 12, 27), "any")


MEETING = "Let's meet Riya at a cafe"


def test_a_wish_to_meet_in_person_is_noted():
    assert read(MEETING)[0].meeting
    # The AI may take "meet" for Google Meet, and their words say otherwise.
    assert read(MEETING, by="video")[0].meeting
    assert not read("Meet Riya on a video call", by="video")[0].meeting
    assert not read(MEETING, intent="something_else")[0].meeting


def test_words_to_pass_on_are_not_a_wish_to_meet():
    said = "Tell Riya we should meet up, I want to talk on Sunday"
    assert not read(said, words_to_send="we should meet up")[0].meeting


@pytest.mark.parametrize(
    "said, filled, is_still",
    [
        ("Sunday", {"day": "sunday"}, True),
        ("ok, a call then", {}, False),
        ("make it video", {"by": "video"}, False),
    ],
)
def test_an_open_wish_to_meet_lasts_until_they_ask_for_a_call(said, filled, is_still):
    earlier, _ = read(MEETING)
    later, _ = read(said, earlier=earlier, is_new_request=False, **filled)
    assert bool(later.meeting) is is_still


def test_an_open_call_can_turn_into_a_wish_to_meet():
    earlier, _ = read()
    later, _ = read("let's meet at a cafe", earlier=earlier, is_new_request=False)
    assert later.meeting


@pytest.mark.parametrize("whole_is_meeting", [True, False])
def test_a_part_that_is_only_a_name_takes_the_wish_from_the_whole(whole_is_meeting):
    whole = Request(meeting=Place("open") if whole_is_meeting else None)
    found = asyncio.run(for_each(FakeReader(), "Riya and Dadi", whole, [(DADI, "Dadi")], NOW))
    assert [bool(r.meeting) for r in found] == [whole_is_meeting]


@pytest.mark.parametrize(
    "said, flags",
    [
        ("Meet Riya and Dadi at a cafe", [True]),
        ("Call Riya tomorrow and Dadi on Sunday at a cafe, to meet up", [True]),
        ("Meet Riya at a cafe and tell Dadi that I'm home", [False]),
    ],
)
def test_the_second_person_has_the_wish_only_if_it_is_theirs(said, flags):
    meeting = None if said.startswith("Call") else Place("open")
    first = Request(person_id=RIYA.id, meeting=meeting)
    reader = FakeReader()
    if "tell Dadi" in said:
        reader.filled = {"intent": "send_thought", "words_to_send": "I'm home"}
    found = asyncio.run(also_asked(reader, said, first, [DADI, RIYA], NOW))
    assert [bool(r.meeting) for r in found] == flags


class TwoAnswers:
    """The AI first takes the words for a change to the open request, and then reads them alone."""

    def __init__(self, first, alone):
        self.first, self.alone, self.asked = first, alone, []

    async def fill_in(self, form, instructions, said):
        if "where" in form["properties"]:
            return {"where": "their_home", "place_said": None}
        self.asked.append(said)
        base = {"intent": "find_moment", "day": "sunday"}
        return base | (self.first if "request_so_far" in said else self.alone)


KEPT_RIYA = {"name_said": "Riya", "person": "Riya", "is_new_request": False}


@pytest.mark.parametrize("is_new", [False, True])
def test_words_that_name_only_someone_else_never_go_to_the_open_person(is_new):
    said = "Dadi ke ghar jaana hai Sunday ko"
    reader = TwoAnswers(
        KEPT_RIYA | {"is_new_request": is_new}, {"name_said": "Dadi", "person": "Dadi"}
    )
    earlier = Request(person_id=RIYA.id, name_said="Riya")
    request = asyncio.run(understand(reader, said, [DADI, RIYA], NOW, earlier))
    assert request.person_id == DADI.id
    assert request.meeting.kind == "their_home"
    assert reader.asked[-1] == said


@pytest.mark.parametrize(
    "said, filled",
    [
        ("Sunday", {}),
        ("also tell her Dadi is fine", {"words_to_send": "Dadi is fine"}),
        ("not Dadi, Riya", {}),
    ],
)
def test_a_change_to_the_open_request_is_not_read_twice(said, filled):
    reader = TwoAnswers(KEPT_RIYA | filled, {"person": "nobody"})
    earlier = Request(person_id=RIYA.id, name_said="Riya")
    request = asyncio.run(understand(reader, said, [DADI, RIYA], NOW, earlier))
    assert request.person_id == RIYA.id
    assert len(reader.asked) == 1


@pytest.mark.parametrize(
    "said, day",
    [
        ("Lunch with Riya on Friday", "friday"),
        ("Talk to Riya today, not on Friday", "today"),
        ("Riya se Friday ko baat karni hai", "friday"),
        ("Riya se aaj baat karni hai", "today"),
    ],
)
def test_the_name_of_today_is_still_the_day_they_said(said, day):
    # NOW is a Friday, and the AI worked out that this is today.
    assert read(said, day="today")[0].when.day == day


def test_a_week_nobody_said_is_not_the_day():
    assert read("Riya ke ghar jaana hai Sunday ko", day="this_week")[0].when.day == "sunday"
    assert read("Riya this week, maybe Sunday", day="this_week")[0].when.day == "this_week"


@pytest.mark.parametrize("name", ["5 baje", "5 बजे", "kal shaam", "6 pm", "शाम को"])
def test_a_time_is_never_a_person(name):
    request, _ = read(f"{name} baat karni hai", name_said=name, person="nobody")
    assert (request.person_id, request.name_said) == (None, None)

    # As the answer to an open request, it is still about the same person.
    earlier = Request(person_id=DADI.id)
    request, _ = read(name, earlier=earlier, name_said=name, person="nobody", is_new_request=False)
    assert request.person_id == DADI.id


@pytest.mark.parametrize(
    ("said", "in_person"),
    [
        ("I want to meet Riya at a cafe tomorrow", True),
        ("Riya se kal cafe mein milna hai", True),
        ("रिया से कल मिलना है", True),
        ("Let's meet up with Riya on Sunday", True),
        ("Google Meet with Riya at 6", False),
        ("Set up a meet with Riya", False),
        ("I want to talk to Riya this week", False),
        ("Riya se baat karni hai", False),
    ],
)
def test_asking_to_see_each_other_is_noticed(said, in_person):
    assert (read(said)[0].meeting is not None) is in_person


@pytest.mark.parametrize(
    "said, day",
    [
        ("मुझे रिया से बात करनी है", "any"),
        ("रिया से बात करनी है।", "any"),
        ("Riya से call करनी है", "any"),
        ("मुझे आज रिया से बात करनी है", "today"),
        ("रिया से थोड़ी देर में बात करनी है", "today"),
        ("Riya se thodi der mein baat karni hai", "today"),
        ("ரியாவிடம் பேசணும்", "any"),
        # We don't know the words for today in Urdu letters, so the AI is believed.
        ("مجھے Riya سے بات کرنی ہے", "today"),
    ],
)
def test_today_that_nobody_said_in_hindi(said, day):
    assert read(said, day="today")[0].when.day == day


def test_a_part_of_the_day_in_hindi_can_be_today():
    assert read("रिया से शाम को बात करनी है", day="today", part="evening")[0].when.day == "today"


def test_a_weekday_in_hindi_with_an_hour_is_not_today():
    said = "रिया से शुक्रवार को 6 बजे के बाद बात करनी है"
    assert read(said, day="today", after="18:00")[0].when.day == "friday"
