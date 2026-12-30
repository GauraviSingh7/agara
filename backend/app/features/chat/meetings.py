"""What differs in a chat when the plan is to meet in person, and not to call."""

from datetime import datetime

from app.agent.in_person import asks_to_meet
from app.agent.meeting_times import meal_in, minutes_to_meet, windows_to_meet
from app.agent.outings import home_in
from app.agent.times import windows_for
from app.agent.understand import Request
from app.features.moments.models import LONGEST_PLACE, Place, Way, Window
from app.voice.context import Person
from app.voice.errors import Refused

# Long enough to catch up, and short enough to say yes to.
USUAL_MINUTES = 20


def length_of(request: Request) -> int:
    if request.meeting:
        return minutes_to_meet(request.minutes, request.when)
    return request.minutes or USUAL_MINUTES


def windows_of(request: Request, now: datetime) -> list[Window]:
    """The time they said would do. `now` is in the asker's time zone."""
    if request.meeting:
        return windows_to_meet(request.when, request.meal, length_of(request), now)
    return windows_for(request.when, length_of(request), now)


def way_of(request: Request, person: Person) -> Way:
    if request.meeting:
        return "in_person"
    # Someone with no app picks up a phone more easily than a video call.
    is_phone = request.by == "phone" or (request.by is None and person.user_id is None)
    return "phone" if is_phone else "meet"


def heard_without_ai(said: str) -> Request:
    """With the AI down, plain words still tell a meeting from a call, with its place left open."""
    meeting = Place("open") if asks_to_meet(said) else None
    return Request(meeting=meeting, meal=meal_in(said) if meeting else None)


def as_a_call(request: Request) -> Request:
    """ "Make it a call instead": the usual 20 minutes, with the same person and days."""
    return request.model_copy(update={"meeting": None, "meal": None, "minutes": None, "by": None})


def with_place(request: Request, typed: str | None, person: Person) -> Request:
    """With the place as they typed it on the card. None leaves it as shown, and "" leaves it
    open."""
    if typed is None or request.meeting is None:
        return request
    words = " ".join(typed.split())
    if len(words) > LONGEST_PLACE:
        raise Refused(f"Keep the place under {LONGEST_PLACE} letters.")
    if not words:
        place = Place("open")
    elif words == request.meeting.words:
        return request
    else:
        place = home_in(words, [person], person.nickname) or Place("named", words)
    return request.model_copy(update={"meeting": place})
