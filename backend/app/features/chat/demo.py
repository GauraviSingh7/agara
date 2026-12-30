"""A chat that is under way, for showing the app. Made-up people only, and no call to Sarvam.

`DEMO_DATA=true` adds it when the app starts, once a day, so its times are always ahead.
"""

from datetime import datetime, time, timedelta
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from app.features.moments.models import Moment, Way, Window, expiry_of, now
from app.features.thoughts.models import Thought
from app.voice.context import VoiceContext

from .models import ChatMessage, MomentCard, ThoughtCard

_NAMESPACE = UUID("a3c5c1de-2b0e-4a57-9a5e-6f3f1c0d7e42")
_INDIA = ZoneInfo("Asia/Kolkata")


async def add_demo_chat(ctx: VoiceContext, om: UUID, riya: UUID, way: Way = "phone") -> None:
    """Om has a call with Riya, an answer from Dadi, and a question from Riya to answer."""
    today = now().astimezone(_INDIA).date()

    def named(what: str) -> UUID:
        return uuid5(_NAMESPACE, f"{today}:{om}:{what}")

    def at(days: int, hour: int) -> datetime:
        return datetime.combine(today + timedelta(days=days), time(hour), _INDIA)

    if await ctx.chat.get(om, named("first")):
        return
    circle = {person.nickname: person for person in await ctx.directory.people(om)}
    dadi, riya_of_om = circle["Dadi"], circle["Riya"]
    [om_of_riya] = [p for p in await ctx.directory.people(riya) if p.user_id == om]
    began = now() - timedelta(minutes=30)

    async def thought(name: str, owner: UUID, person: UUID, words: str, **fields) -> Thought:
        said = Thought(
            id=named(name),
            owner_id=owner,
            person_id=person,
            kind="text",
            words=words,
            words_state="ready",
            sent_at=began,
            **{"words_language": "en-IN", "listener_language": "en-IN"} | fields,
        )
        await ctx.thoughts.add(said)
        return said

    async def moment(name: str, asker: UUID, person: UUID, other: UUID, note: Thought, **fields):
        options = [at(1, 17), at(2, 11), at(3, 19)]
        asked = Moment(
            id=named(name),
            asker_id=asker,
            person_id=person,
            other_id=other,
            minutes=20,
            way=way,
            windows=[Window(at(1, 9), at(3, 21))],
            options=options,
            expires_at=expiry_of(options),
            thought_id=note.id,
            **fields,
        )
        await ctx.moments.add(asked)
        return MomentCard(moment_id=asked.id)

    async def chat(owner: UUID, *lines: tuple[str, object]) -> None:
        for number, (name, line) in enumerate(lines):
            is_mine = isinstance(line, str)
            await ctx.chat.add(
                ChatMessage(
                    id=named(name),
                    owner_id=owner,
                    author="me" if is_mine else "agent",
                    words=line if is_mine else None,
                    card=None if is_mine else line,
                    created_at=began + timedelta(minutes=number * 5),
                )
            )

    letter = await thought(
        "letter",
        om,
        dadi.id,
        "I made your dal today. It was nearly as good as yours.",
        translation="आज मैंने आपकी वाली दाल बनाई। लगभग आपके जैसी ही बनी थी।",
        listener_language="hi-IN",
    )
    answer = await thought(
        "answer",
        om,
        dadi.id,
        "अगली बार हींग थोड़ी पहले डालना। ख़ुश रहो।",
        translation="Next time, add the hing a little earlier. Be happy.",
        words_language="hi-IN",
        from_side="them",
        reply_to=letter.id,
        agreed_at=began,
    )
    ask = await thought("ask", om, riya_of_om.id, "It has been too long. When can we talk?")
    agreed = await moment(
        "agreed", om, riya_of_om.id, riya, ask, state="agreed", chosen_start=at(1, 17)
    )
    trip = await thought("trip", riya, om_of_riya.id, "Can we plan the trip to Jaipur?")
    question = await moment("question", riya, om_of_riya.id, om, trip)

    # The first line goes in last, so a start that was cut off is simply done again.
    await chat(
        riya,
        ("riya agreed", agreed),
        ("riya asks", f"{om_of_riya.nickname} se Jaipur ke baare mein baat karni hai"),
        ("riya question", question),
    )
    await chat(
        om,
        ("om letter", ThoughtCard(thought_id=letter.id, owner_id=om)),
        ("om answer", ThoughtCard(thought_id=answer.id, owner_id=om)),
        ("om asks", "Riya se is hafte baat karni hai"),
        ("om agreed", agreed),
        ("om question", question),
    )
    first = ChatMessage(
        id=named("first"),
        owner_id=om,
        author="me",
        words="Tell Dadi I made her dal today",
        created_at=began - timedelta(minutes=1),
    )
    await ctx.chat.add(first)
