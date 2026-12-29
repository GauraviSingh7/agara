"""The few words that WhatsApp shows before the guest page opens."""

from dataclasses import dataclass

from app.features.moments.models import Way
from app.features.thoughts.models import Kind
from app.voice.context import Person
from app.voice.languages import interface


@dataclass(frozen=True)
class Preview:
    language: str
    title: str
    description: str


_TITLE = {
    "hi": "{nickname}, {name} ने आपके लिए कुछ भेजा है",
    "pa": "{nickname}, {name} ਨੇ ਤੁਹਾਡੇ ਲਈ ਕੁਝ ਭੇਜਿਆ ਹੈ",
    "en": "{nickname}, something from {name}",
}
_ACTION: dict[str, dict[Kind, str]] = {
    "hi": {
        "voice": "सुनने के लिए छुएँ।",
        "photo": "देखने के लिए छुएँ।",
        "text": "पढ़ने के लिए छुएँ।",
    },
    "pa": {
        "voice": "ਸੁਣਨ ਲਈ ਛੂਹੋ।",
        "photo": "ਦੇਖਣ ਲਈ ਛੂਹੋ।",
        "text": "ਪੜ੍ਹਨ ਲਈ ਛੂਹੋ।",
    },
    "en": {"voice": "Tap to listen.", "photo": "Tap to see.", "text": "Tap to read."},
}
_NO_APP = {"hi": "कोई ऐप नहीं चाहिए।", "pa": "ਕਿਸੇ ਐਪ ਦੀ ਲੋੜ ਨਹੀਂ।", "en": "No app needed."}
_SHARE = {
    "hi": "{nickname}, यह आपके लिए है 💙",
    "pa": "{nickname}, ਇਹ ਤੁਹਾਡੇ ਲਈ ਹੈ 💙",
    "en": "{nickname}, this is for you 💙",
}
# Hindi and Punjabi verbs would need the sender's gender here, so this is said without one.
_SHARE_TIMES = {
    "hi": "{nickname}, {name} से बात करने का समय चुनिए 💙",
    "pa": "{nickname}, {name} ਨਾਲ ਗੱਲ ਕਰਨ ਦਾ ਸਮਾਂ ਚੁਣੋ 💙",
    "en": "{nickname}, pick a time to talk to {name} 💙",
}
# A preview and a message show on a locked phone, so neither ever says where.
_MEET_TITLE = {
    "hi": "{nickname}, {name} से मिलने का समय चुनिए",
    "pa": "{nickname}, {name} ਨੂੰ ਮਿਲਣ ਦਾ ਸਮਾਂ ਚੁਣੋ",
    "en": "{nickname}, pick a time to meet {name}",
}

# For a link that no longer works, so the preview gives nothing away.
CLOSED = Preview("en", "Agara", "Small thoughts between people who love each other.")


def share_message(person: Person, sender_name: str, url: str, way: Way | None) -> str:
    """`way` is how they are asked to get together. None for a thought with no question."""
    code = interface(person.language)
    if way == "in_person":
        line = f"{_MEET_TITLE[code]} 💙"
    else:
        line = (_SHARE if way is None else _SHARE_TIMES)[code]
    return f"{line.format(nickname=person.nickname, name=sender_name)}\n{url}"


def preview(
    sender_name: str, nickname: str, language: str, kind: Kind, way: Way | None = None
) -> Preview:
    """Says who it is from and never what was said: a preview shows on a locked phone."""
    code = interface(language)
    title = _MEET_TITLE if way == "in_person" else _TITLE
    return Preview(
        language=code,
        title=title[code].format(nickname=nickname, name=sender_name),
        description=f"{_ACTION[code][kind]} {_NO_APP[code]}",
    )
