"""The few words that WhatsApp shows before the guest page opens."""

from dataclasses import dataclass

from app.features.moments.models import Way
from app.features.thoughts.models import Kind
from app.voice.context import Person
from app.voice.messages import messages_in


@dataclass(frozen=True)
class Preview:
    language: str
    title: str
    description: str


# For a link that no longer works, so the preview gives nothing away.
CLOSED = Preview("en", "Agara", "Small thoughts between people who love each other.")


def share_message(
    person: Person, sender_name: str, url: str, way: Way | None, kind: Kind = "text"
) -> str:
    """`way` is how they are asked to get together. None for a thought with no question."""
    words = messages_in(person.language)
    if way is not None:
        line = words.ask_to_meet if way == "in_person" else words.ask_to_talk
    else:
        line = words.share.replace("{thing}", words.thing[kind])
        line = line.replace("{action}", words.open_link[kind])
    return f"{line.format(nickname=person.nickname, name=sender_name)}\n\n{url}"


def preview(
    sender_name: str, nickname: str, language: str, kind: Kind, way: Way | None = None
) -> Preview:
    """Says who it is from and never what was said: a preview shows on a locked phone."""
    words = messages_in(language)
    title = words.meet_title if way == "in_person" else words.title
    return Preview(
        language=language.split("-")[0],
        title=title.format(nickname=nickname, name=sender_name),
        description=f"{words.tap[kind]} {words.no_app}",
    )
