"""The chat between a person and their agent.

A card is kept as the few facts behind it. What a person sees is worked out each time, so an
old card always shows how things stand now.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, ConfigDict, Field

from app.agent.repeats import Repeats
from app.agent.understand import Intent, Request
from app.calendar.events import CalendarEvent
from app.features.moments.models import Place, Way, Window, now
from app.features.moments.place_out import PlaceOut
from app.features.places.models import Kind
from app.features.reminders.store import State as ReminderState
from app.features.suggestions.reasons import Code
from app.features.suggestions.sets import State as SetState
from app.features.thoughts.models import SeenThought

Author = Literal["me", "agent"]
# A search for places, and how it went when it did not end in cards.
Places = Literal["looking", "none"]
# A search takes under two minutes. One still "looking" after this was lost, as by a restart.
LOOKING_FOR = timedelta(minutes=3)
# Why the agent asks who is meant.
# With none_planned, only the people they have no call with are shown.
WhyWho = Literal[
    "nobody_named", "none_planned", "not_in_circle", "not_heard", "no_answer", "daily_limit"
]
# The last three are for someone with no people yet, who can't tap a name instead.
WhyHelp = Literal[
    "not_understood",
    "nobody_yet",
    "time_passed",
    "not_heard",
    "no_answer",
    "daily_limit",
    # They have no call with that person.
    "no_call",
    # They said no to what the agent proposed.
    "left_alone",
    # Something to remember about someone who is not in their circle, or whom they did not name.
    "about_whom",
    "hello",
    "thanks",
    "bye",
    "no_message",
    "no_calls",
    # They said yes, and nothing waits for one.
    "nothing_open",
    "weekly_stopped",
    # Several plans wait for a yes, so a typed one could be for any of them.
    "tap_each",
]


class _Kept(BaseModel):
    model_config = ConfigDict(frozen=True)


class WhoCard(_Kept):
    """Asks who they mean. Tapping a name needs no AI."""

    kind: Literal["who"] = "who"
    why: WhyWho
    request: Request


class PlanCard(_Kept):
    """What the agent understood. Nothing is sent before the person says yes."""

    kind: Literal["plan"] = "plan"
    request: Request
    # Times to offer. Empty when only a thought is sent.
    options: list[datetime] = []
    way: Way = "meet"
    # They named the time themselves, in an answer from their page.
    from_answer: bool = False
    # The agent brought this up by itself, for a call that is every week.
    is_again_this_week: bool = False
    # What they once said about this person that these times fit.
    memory_ids: list[UUID] = []
    # Set once they tap "Find us a place", until cards with places take this card's place.
    places: Places | None = None
    looking_since: datetime | None = None

    def places_at(self, at: datetime) -> Places | None:
        lost = self.places == "looking" and at - self.looking_since >= LOOKING_FOR
        return "none" if lost else self.places


class NoTimesCard(_Kept):
    """Nothing fits what they asked for. They can say another day."""

    kind: Literal["no_times"] = "no_times"
    request: Request


class CallCard(_Kept):
    """Someone to ring themselves, now or at `best_time`."""

    kind: Literal["call"] = "call"
    person_id: UUID
    best_time: datetime | None = None
    # A second person they asked for in the same message.
    left_out: str | None = None
    # They asked to meet, and this person can only be rung to agree on it.
    meeting: Place | None = None
    # Set when the agent suggested this call, so tapping Call marks the suggestion acted on.
    nudge_id: UUID | None = None
    # The reminder kept for `best_time`, for someone who can only be rung.
    reminder_id: UUID | None = None
    # They named the time themselves, so it went into their own calendar too.
    in_calendar: bool = False


class MomentCard(_Kept):
    """A request to talk, for either of the two people."""

    kind: Literal["moment"] = "moment"
    moment_id: UUID


class MoveCard(_Kept):
    """Other times for a call. The agreed time stands until they say yes."""

    kind: Literal["move"] = "move"
    moment_id: UUID
    # How the call stood when this was worked out. If it changed since, this is out of date.
    round: int
    start: datetime | None
    # Empty when nothing else suits both.
    options: list[datetime]
    windows: list[Window]
    refused: list[datetime]
    from_answer: bool = False
    # How long it would be then, if that is what changes.
    minutes: int | None = None


class CancelCard(_Kept):
    """Asks before a call is called off."""

    kind: Literal["cancel"] = "cancel"
    moment_id: UUID


class TalkedCard(_Kept):
    """After a call: "Did you two talk?" The answer tells the agent who to suggest next."""

    kind: Literal["talked"] = "talked"
    person_id: UUID
    answer: Literal["yes", "no"] | None = None
    # in_person asks "Did you two meet?".
    way: Way = "meet"


class DroppedCard(_Kept):
    """They deleted an agreed call in Google Calendar. Asks what they would like."""

    kind: Literal["dropped"] = "dropped"
    moment_id: UUID
    # Once the call has moved on, there is nothing left to ask.
    round: int


class ThoughtCard(_Kept):
    """A thought that was sent, or one that arrived. It may belong to the other person."""

    kind: Literal["thought"] = "thought"
    thought_id: UUID
    owner_id: UUID


class HelpCard(_Kept):
    """What the agent can do, for anything it can't."""

    kind: Literal["help"] = "help"
    why: WhyHelp


class ReminderCard(_Kept):
    """One reminder: just kept, or due now."""

    kind: Literal["reminder"] = "reminder"
    reminder_id: UUID
    is_due: bool = False
    # What was asked for, so that "tomorrow at 6" or "not Sunday, Monday" still makes sense.
    request: Request | None = None
    # They asked for it every day or every week.
    is_only_once: bool = False


class RemindersCard(_Kept):
    """Everything on their list, as it is now."""

    kind: Literal["reminders"] = "reminders"


class CalendarCard(_Kept):
    """What was in their own calendar when they asked. Asking Google each time the chat loads
    would be slow, and would change what they were told."""

    kind: Literal["calendar"] = "calendar"
    state: Literal["found", "not_connected", "unavailable"]
    start: datetime
    end: datetime
    events: list[CalendarEvent] = []


class MemoryCard(_Kept):
    """Something they said about a person, which the agent keeps from now on."""

    kind: Literal["memory"] = "memory"
    memory_id: UUID
    person_id: UUID
    # It took the place of something they said before.
    is_changed: bool = False


class MemoriesCard(_Kept):
    """What they said about one person, or about everyone, as it is now."""

    kind: Literal["memories"] = "memories"
    person_id: UUID | None = None
    # They asked to forget something, and choose what.
    to_forget: bool = False


class SuggestionsCard(_Kept):
    """Places for two people to meet at, for either of them."""

    kind: Literal["suggestions"] = "suggestions"
    set_id: UUID
    # The asker's own request, to turn into a call instead. The other person's card has none.
    request: Request | None = None


class NearbyCard(_Kept):
    """Both pressed "Up for a plan?". Nothing about where."""

    kind: Literal["nearby"] = "nearby"
    # The other one, in the reader's circle.
    person_id: UUID


class LinkedCard(_Kept):
    """Someone answered the reader's invite, and that linked them."""

    kind: Literal["linked"] = "linked"
    # Who the invite was for, in the reader's circle.
    person_id: UUID


Card = Annotated[
    WhoCard
    | PlanCard
    | NoTimesCard
    | CallCard
    | MomentCard
    | MoveCard
    | CancelCard
    | DroppedCard
    | TalkedCard
    | ThoughtCard
    | HelpCard
    | ReminderCard
    | RemindersCard
    | MemoryCard
    | MemoriesCard
    | CalendarCard
    | SuggestionsCard
    | NearbyCard
    | LinkedCard,
    Field(discriminator="kind"),
]


@dataclass(frozen=True)
class ChatMessage:
    """One row. The person's messages have words or a voice, and the agent's have a card."""

    owner_id: UUID
    author: Author
    words: str | None = None
    voice_path: str | None = None
    duration_ms: int | None = None
    card: Card | None = None
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=now)


class Choice(BaseModel):
    person_id: UUID
    nickname: str


class WhoOut(BaseModel):
    kind: Literal["who"] = "who"
    why: WhyWho
    name_said: str | None
    people: list[Choice]


class PlanOut(BaseModel):
    kind: Literal["plan"] = "plan"
    intent: Intent
    nickname: str
    # The one it reaches them in, and whether that was asked for just this once.
    language: str
    is_language_asked: bool
    # They have the app, so it reaches their own chat. Otherwise it goes by WhatsApp.
    has_app: bool
    minutes: int | None
    options: list[datetime]
    way: Way
    words_to_send: str | None
    # The note that would go along, and what is said in it.
    voice_url: str | None
    voice_ms: int | None
    voice_words: str | None
    from_answer: bool
    # What they asked for that this plan does not do.
    left_out: str | None
    # They asked for one call with several people, and get one with each.
    is_apart: bool
    is_only_once: bool
    repeats: Repeats | None
    is_again_this_week: bool
    because: list[str]
    place: PlaceOut | None
    # "Find us a place" can be offered.
    can_suggest: bool
    # They have not said which area they start from, so that is asked first.
    needs_area: bool
    places: Places | None


class NoTimesOut(BaseModel):
    kind: Literal["no_times"] = "no_times"
    nickname: str
    way: Way


class CallOut(BaseModel):
    kind: Literal["call"] = "call"
    nickname: str
    # Sent back when Call is tapped, so the server can ask "Did you two talk?" afterwards.
    person_id: UUID
    nudge_id: UUID | None
    reminder_id: UUID | None
    phone: str | None
    best_time: datetime | None
    # Where `best_time` is kept now. None once it was removed or moved.
    kept_in: Literal["reminders", "calendar"] | None
    left_out: str | None
    # in_person: ring them to agree on where and when to meet.
    way: Literal["phone", "in_person"]
    place: PlaceOut | None


class MomentOut(BaseModel):
    kind: Literal["moment"] = "moment"
    moment_id: UUID
    # The other person, as this person knows them.
    nickname: str
    is_mine: bool
    has_app: bool
    minutes: int
    way: Way
    place: PlaceOut | None
    # The film they watch together during the call.
    watching: str | None
    # out_of_times: nothing left suits both, and the asker can let the agents look further ahead.
    state: Literal["asking", "agreed", "none_suited", "out_of_times", "cancelled", "over"]
    # The agreed time that was given up, when the call was moved or cancelled.
    moved_from: datetime | None
    round: int
    # Other times were turned down before these.
    is_again: bool
    # The asker's agent asks again each week.
    is_weekly: bool
    # Your agent may agree with this person by itself. Never true for the asker.
    agent_may_agree: bool
    options: list[datetime]
    chosen_start: datetime | None
    join_url: str | None
    thought: SeenThought | None
    # For making the WhatsApp link. Only its own sender gets it.
    thought_id: UUID | None


class MoveOut(BaseModel):
    kind: Literal["move"] = "move"
    nickname: str
    # The agreed time. None while they are still being asked.
    start: datetime | None
    options: list[datetime]
    from_answer: bool
    minutes: int | None
    way: Way
    place: PlaceOut | None


class CancelOut(BaseModel):
    kind: Literal["cancel"] = "cancel"
    nickname: str
    has_app: bool
    start: datetime | None
    way: Way
    place: PlaceOut | None


class TalkedOut(BaseModel):
    kind: Literal["talked"] = "talked"
    nickname: str
    # To open the recording screen for them after "No answer".
    person_id: UUID
    language: str
    answer: Literal["yes", "no"] | None
    way: Way


class DroppedOut(BaseModel):
    kind: Literal["dropped"] = "dropped"
    nickname: str
    has_app: bool
    start: datetime
    way: Way
    place: PlaceOut | None


class ThoughtCardOut(BaseModel):
    kind: Literal["thought"] = "thought"
    nickname: str
    is_mine: bool
    has_app: bool
    thought: SeenThought
    thought_id: UUID | None


class HelpOut(BaseModel):
    kind: Literal["help"] = "help"
    why: WhyHelp


class ReminderLine(BaseModel):
    reminder_id: UUID
    next_free: bool
    what: str
    at: datetime | None
    state: ReminderState
    repeats: Repeats | None


class ReminderOut(ReminderLine):
    kind: Literal["reminder"] = "reminder"
    is_due: bool
    is_only_once: bool


class RemindersOut(BaseModel):
    kind: Literal["reminders"] = "reminders"
    reminders: list[ReminderLine]


class MemoryLine(BaseModel):
    memory_id: UUID
    nickname: str
    words: str


class MemoryOut(BaseModel):
    kind: Literal["memory"] = "memory"
    # None once it is forgotten.
    memory: MemoryLine | None
    is_used_for_times: bool
    # A birthday they are reminded of.
    reminds_at: datetime | None
    is_changed: bool


class MemoriesOut(BaseModel):
    kind: Literal["memories"] = "memories"
    # None when it is about everyone.
    nickname: str | None
    to_forget: bool
    memories: list[MemoryLine]


class SuggestedPlaceOut(BaseModel):
    place_id: str
    name: str
    kind: Kind
    area: str
    # About the reader and the place, and nothing else.
    reasons: list[Code]
    # The web page that names it, and that page's host to show.
    source_url: str
    source: str
    # Its opening hours as that page wrote them. None when we don't know them.
    hours_listed: str | None
    check_first: bool
    map_url: str | None


class TimeOut(BaseModel):
    start: datetime
    place_ids: list[str]


class SuggestionsOut(BaseModel):
    kind: Literal["suggestions"] = "suggestions"
    set_id: UUID
    nickname: str
    mine: bool
    state: SetState
    cards: list[SuggestedPlaceOut]
    # Empty until it is sent.
    times: list[TimeOut]
    # The asker is told only yes or no, never what kind of no.
    agreed: bool | None
    place_name: str | None
    chosen_start: datetime | None
    # They have not said what they like yet.
    asks_tastes: bool


class NearbyOut(BaseModel):
    kind: Literal["nearby"] = "nearby"
    nickname: str
    person_id: UUID


class LinkedOut(BaseModel):
    kind: Literal["linked"] = "linked"
    nickname: str
    person_id: UUID


CardOut = Annotated[
    WhoOut
    | PlanOut
    | NoTimesOut
    | CallOut
    | MomentOut
    | MoveOut
    | CancelOut
    | DroppedOut
    | TalkedOut
    | ThoughtCardOut
    | HelpOut
    | ReminderOut
    | RemindersOut
    | MemoryOut
    | MemoriesOut
    | CalendarCard
    | SuggestionsOut
    | NearbyOut
    | LinkedOut,
    Field(discriminator="kind"),
]


class MessageOut(BaseModel):
    id: UUID
    author: Author
    words: str | None
    voice_url: str | None
    duration_ms: int | None
    card: CardOut | None
    created_at: datetime


class PersonIn(BaseModel):
    person_id: UUID


class TalkedIn(BaseModel):
    talked: bool


class DroppedIn(BaseModel):
    choice: Literal["move", "cancel", "keep"]


class YesIn(BaseModel):
    """The words to send. Without them, the voice note from the chat goes instead."""

    words: str | None = None
    # For a meeting: the place as typed or changed on the card. "" leaves it open, and None is as
    # shown.
    place: str | None = None
    # "Make it a call instead": the new plan is shown, and nothing is sent.
    as_call: bool = False
