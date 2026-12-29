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
    "mr": "{nickname}, {name} यांनी तुमच्यासाठी काहीतरी पाठवले आहे",
    "bn": "{nickname}, {name} আপনার জন্য কিছু পাঠিয়েছেন",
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
    "mr": {
        "voice": "ऐकण्यासाठी स्पर्श करा.",
        "photo": "पाहण्यासाठी स्पर्श करा.",
        "text": "वाचण्यासाठी स्पर्श करा.",
    },
    "bn": {
        "voice": "শুনতে ছুঁয়ে দিন।",
        "photo": "দেখতে ছুঁয়ে দিন।",
        "text": "পড়তে ছুঁয়ে দিন।",
    },
    "en": {"voice": "Tap to listen.", "photo": "Tap to see.", "text": "Tap to read."},
}
_NO_APP = {
    "hi": "कोई ऐप नहीं चाहिए।",
    "pa": "ਕਿਸੇ ਐਪ ਦੀ ਲੋੜ ਨਹੀਂ।",
    "mr": "कोणत्याही ॲपची गरज नाही.",
    "bn": "কোনো অ্যাপ লাগবে না।",
    "en": "No app needed.",
}
# What goes into WhatsApp with the link. It says who it is from, what it is, and that nothing has to
# be installed, so that it reads as a message from someone they know and not as a link from a
# stranger. It has a plain :) and no emoji, which some versions of WhatsApp on a computer showed
# as a broken character. Hindi and Punjabi verbs would need the sender's gender, so those lines
# are said without one. Bengali verbs do not.
_SHARE = {
    "hi": "{nickname}, {name} ने आपके लिए {thing} है :)\n{action} किसी ऐप की ज़रूरत नहीं।",
    "pa": "{nickname}, {name} ਨੇ ਤੁਹਾਡੇ ਲਈ {thing} ਹੈ :)\n{action} ਕਿਸੇ ਐਪ ਦੀ ਲੋੜ ਨਹੀਂ।",
    "mr": "{nickname}, {name} यांनी तुमच्यासाठी {thing} आहे :)\n{action} कोणत्याही ॲपची गरज नाही.",
    "bn": "{nickname}, {name} আপনার জন্য {thing} :)\n{action} কোনো অ্যাপ লাগবে না।",
    "en": "Hi {nickname}, {name} sent you {thing} on Agara :)\n{action} No app or sign-up needed.",
}
_THING = {
    "hi": {"voice": "एक वॉइस नोट भेजा", "photo": "एक तस्वीर भेजी", "text": "एक संदेश भेजा"},
    "pa": {"voice": "ਇੱਕ ਵੌਇਸ ਨੋਟ ਭੇਜਿਆ", "photo": "ਇੱਕ ਤਸਵੀਰ ਭੇਜੀ", "text": "ਇੱਕ ਸੁਨੇਹਾ ਭੇਜਿਆ"},
    "mr": {"voice": "एक व्हॉइस नोट पाठवली", "photo": "एक फोटो पाठवला", "text": "एक संदेश पाठवला"},
    "bn": {
        "voice": "একটা ভয়েস নোট পাঠিয়েছেন",
        "photo": "একটা ছবি পাঠিয়েছেন",
        "text": "একটা মেসেজ পাঠিয়েছেন",
    },
    "en": {"voice": "a voice note", "photo": "a photo", "text": "a message"},
}
_OPEN = {
    "hi": {
        "voice": "सुनने के लिए लिंक खोलिए।",
        "photo": "देखने के लिए लिंक खोलिए।",
        "text": "पढ़ने के लिए लिंक खोलिए।",
    },
    "pa": {
        "voice": "ਸੁਣਨ ਲਈ ਲਿੰਕ ਖੋਲ੍ਹੋ।",
        "photo": "ਦੇਖਣ ਲਈ ਲਿੰਕ ਖੋਲ੍ਹੋ।",
        "text": "ਪੜ੍ਹਨ ਲਈ ਲਿੰਕ ਖੋਲ੍ਹੋ।",
    },
    "mr": {
        "voice": "ऐकण्यासाठी लिंक उघडा.",
        "photo": "पाहण्यासाठी लिंक उघडा.",
        "text": "वाचण्यासाठी लिंक उघडा.",
    },
    "bn": {
        "voice": "শুনতে লিংকটা খুলুন।",
        "photo": "দেখতে লিংকটা খুলুন।",
        "text": "পড়তে লিংকটা খুলুন।",
    },
    "en": {
        "voice": "Open the link to listen.",
        "photo": "Open the link to see it.",
        "text": "Open the link to read it.",
    },
}
_SHARE_TIMES = {
    "hi": (
        "{nickname}, {name} से बात करने का समय चुनिए :)\n"
        "जो समय आपको ठीक लगे, वही चुनिए। किसी ऐप की ज़रूरत नहीं।"
    ),
    "pa": (
        "{nickname}, {name} ਨਾਲ ਗੱਲ ਕਰਨ ਦਾ ਸਮਾਂ ਚੁਣੋ :)\n"
        "ਜੋ ਸਮਾਂ ਤੁਹਾਨੂੰ ਠੀਕ ਲੱਗੇ, ਉਹੀ ਚੁਣੋ। ਕਿਸੇ ਐਪ ਦੀ ਲੋੜ ਨਹੀਂ।"
    ),
    "mr": (
        "{nickname}, {name} यांच्याशी बोलण्याची वेळ निवडा :)\n"
        "तुम्हाला सोयीची असेल तीच वेळ निवडा. कोणत्याही ॲपची गरज नाही."
    ),
    "bn": (
        "{nickname}, {name}-এর সঙ্গে কথা বলার সময় বেছে নিন :)\n"
        "যে সময়টা আপনার সুবিধা, সেটাই বেছে নিন। কোনো অ্যাপ লাগবে না।"
    ),
    "en": (
        "Hi {nickname}, {name} would like to talk to you :)\n"
        "Pick a time that suits you. No app or sign-up needed."
    ),
}
_SHARE_MEET = {
    "hi": (
        "{nickname}, {name} से मिलने का समय चुनिए :)\n"
        "जो समय आपको ठीक लगे, वही चुनिए। किसी ऐप की ज़रूरत नहीं।"
    ),
    "pa": (
        "{nickname}, {name} ਨੂੰ ਮਿਲਣ ਦਾ ਸਮਾਂ ਚੁਣੋ :)\n"
        "ਜੋ ਸਮਾਂ ਤੁਹਾਨੂੰ ਠੀਕ ਲੱਗੇ, ਉਹੀ ਚੁਣੋ। ਕਿਸੇ ਐਪ ਦੀ ਲੋੜ ਨਹੀਂ।"
    ),
    "mr": (
        "{nickname}, {name} यांना भेटण्याची वेळ निवडा :)\n"
        "तुम्हाला सोयीची असेल तीच वेळ निवडा. कोणत्याही ॲपची गरज नाही."
    ),
    "bn": (
        "{nickname}, {name}-এর সঙ্গে দেখা করার সময় বেছে নিন :)\n"
        "যে সময়টা আপনার সুবিধা, সেটাই বেছে নিন। কোনো অ্যাপ লাগবে না।"
    ),
    "en": (
        "Hi {nickname}, {name} would like to meet you :)\n"
        "Pick a time that suits you. No app or sign-up needed."
    ),
}
# A preview and a message show on a locked phone, so neither ever says where.
_MEET_TITLE = {
    "hi": "{nickname}, {name} से मिलने का समय चुनिए",
    "pa": "{nickname}, {name} ਨੂੰ ਮਿਲਣ ਦਾ ਸਮਾਂ ਚੁਣੋ",
    "mr": "{nickname}, {name} यांना भेटण्याची वेळ निवडा",
    "bn": "{nickname}, {name}-এর সঙ্গে দেখা করার সময় বেছে নিন",
    "en": "{nickname}, pick a time to meet {name}",
}

# For a link that no longer works, so the preview gives nothing away.
CLOSED = Preview("en", "Agara", "Small thoughts between people who love each other.")


def share_message(
    person: Person, sender_name: str, url: str, way: Way | None, kind: Kind = "text"
) -> str:
    """`way` is how they are asked to get together. None for a thought with no question."""
    code = interface(person.language)
    if way == "in_person":
        line = _SHARE_MEET[code]
    elif way is not None:
        line = _SHARE_TIMES[code]
    else:
        line = _SHARE[code].replace("{thing}", _THING[code][kind])
        line = line.replace("{action}", _OPEN[code][kind])
    return f"{line.format(nickname=person.nickname, name=sender_name)}\n\n{url}"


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
