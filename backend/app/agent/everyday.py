"""Everyday words that need no AI: thanks, "what did Riya say?", "cancel the milk reminder".

These answer at once and for free, and work when Sarvam does not. They know English, and Hindi,
Punjabi and Marathi in both scripts. Anything else goes on to the AI.
"""

import re
from typing import Literal

from .plain_words import is_late, known_words
from .repeats import repeats_said
from .twins import in_hindi

SmallTalk = Literal["hello", "thanks", "bye"]
Ask = Literal["what_they_said", "whom_to_call", "next_call"]

_HELLO = {"hi", "hello", "hey", "hii", "namaste", "namaskar", "नमस्ते", "नमस्कार", "morning"}
_HELLO |= {"afternoon", "evening"}
_THANKS = {"thanks", "thank", "thankyou", "thx", "shukriya", "dhanyavaad", "dhanyavad"}
_THANKS |= {"शुक्रिया", "धन्यवाद", "great", "nice", "perfect", "awesome", "cool", "ok", "okay"}
_THANKS |= {"badhiya", "accha", "acha", "बढ़िया", "अच्छा"}
_BYE = {"bye", "goodbye", "goodnight", "night", "alvida", "अलविदा"}
# Words that may stand next to those without changing them.
_ALSO = {"good", "you", "so", "much", "very", "a", "lot", "that", "is", "it", "was", "there", "ji"}
_ALSO |= {"how", "are", "for", "the", "help", "your", "bahut", "aapka", "जी", "बहुत", "आपका"}

_WHAT_THEY_SAID = re.compile(
    r"\bwhat\s+(did|has|have)\b.*\b(say|said|write|written|send|sent|tell|told)\b"
    r"|^\W*(what|show|read|play)\b.*\b(last|latest|new)\s+(message|note|thought)"
    r"|\bkya\s+(kaha|bola|likha|bheja)\b|क्या\s+(कहा|बोला|लिखा|भेजा)",
    re.IGNORECASE,
)
_WHOM_TO_CALL = re.compile(
    r"\bwho(m)?\s+(should|can|could|do|shall)\s+i\s+(call|talk|ring|phone|speak)"
    r"|\bkis(se|ko|ke)\s+(\w+\s+)?(baat|call|phone)\s+(kar|lag)"
    r"|किस(से|को)\s+(\S+\s+)?(बात|कॉल|फ़ोन|फोन)\s+(कर|लग)",
    re.IGNORECASE,
)
_NEXT_CALL = re.compile(
    r"\b(next|upcoming)\s+call|\bwhen(\s+is|'s|’s)\s+(my|our|the)\s+call\b"
    r"|\b(agli|meri)\s+(agli\s+)?(call|baat)\b.*\bkab\b|(अगली|मेरी)\s+(अगली\s+)?(कॉल|बात).*कब",
    re.IGNORECASE,
)

_REMINDER = re.compile(r"\breminders?\b|रिमाइंडर", re.IGNORECASE)
_REMOVE = re.compile(
    r"\b(cancel|delete|remove|drop|clear|stop|hata\w*)\b|हटा|रद्द|कैंसल", re.IGNORECASE
)
_STOP = re.compile(r"\b(stop|end|cancel|band|bandh|don'?t|no\s+more)\b|बंद|रद्द|मत", re.IGNORECASE)
_CHANGE = re.compile(
    r"\b(move|change|shift|reschedule|postpone|push|make|badal\w*|badl\w*)\b|बदल", re.IGNORECASE
)

_MINUTES = re.compile(
    r"(?<!\bin )(?<!\d)(?P<number>\d{1,3})[\s-]*(?P<unit>min\w*|hours?|hrs?|ghant\w*|मिनट|घंट\S*)"
    r"(?!\s+(later|earlier|early|late|baad|pehle|बाद|पहले))",
    re.IGNORECASE,
)
_HALF_HOUR = re.compile(r"\bhalf\s+an?\s+hour\b|\baadh[ae]\s+ghant|आध[ाे]\s+घंट", re.IGNORECASE)
_ONE_HOUR = re.compile(r"\b(an|one|ek)\s+(hour|ghant\w*)|एक\s+घंट", re.IGNORECASE)
_RESIZE = re.compile(
    r"\bmake\s+(the|my|our|it|that|this|\w+'?s)\b|\b(change|extend|shorten|increase|reduce|longer"
    r"|shorter|instead|badha\w*|kar\s*d[oe]|kar\s+dijiye|rakh\w*)\b|बढ़ा|कर\s+(दो|दीजिए)|रख",
    re.IGNORECASE,
)
_A_CALL = re.compile(r"\b(call|baat|it)\b|कॉल|बात", re.IGNORECASE)
_A_NEW_ONE = re.compile(
    r"\b(new|another|also|fix|set|naya|nayi|aur\s+ek)\b|नई|एक\s+और", re.IGNORECASE
)


# "Kal milte hain" and "see you Sunday", with nobody named, say goodbye. They arrange nothing.
_GOODBYE = re.compile(
    r"^\W*(?:(?:ok|okay|accha|acha|chalo|theek\s+hai|bye|अच्छा|चलो)\W+)*(?:"
    r"(?:(?:kal|phir|fir)\s+)?milte\s+(?:hain|hai)|(?:(?:कल|फिर)\s+)?मिलते\s+(?:हैं|है)"
    r"|see\s+(?:you|ya)(?:\s+(?:soon|later|tomorrow|then))?)\W*$",
    re.IGNORECASE,
)


def small_talk(said: str) -> SmallTalk | None:
    """Only when there is nothing else in it."""
    if _GOODBYE.search(in_hindi(said)):
        return "bye"
    words = known_words(said)
    for kind, known in (("hello", _HELLO), ("bye", _BYE), ("thanks", _THANKS)):
        if words & known and words <= _HELLO | _BYE | _THANKS | _ALSO:
            return kind
    return None


def begins_as_small_talk(said: str) -> SmallTalk | None:
    """For "hi Agara", which nobody understood as anything else."""
    first = next(iter(re.split(r"[\s,.!]+", in_hindi(said).strip())), "")
    return small_talk(first)


def what_they_ask(said: str) -> Ask | None:
    said = in_hindi(said)
    if _WHAT_THEY_SAID.search(said):
        return "what_they_said"
    if _WHOM_TO_CALL.search(said):
        return "whom_to_call"
    return "next_call" if _NEXT_CALL.search(said) else None


def wants_a_new_one(said: str) -> bool:
    """ "Another call with Riya", when there is one already."""
    return _A_NEW_ONE.search(in_hindi(said)) is not None


def stops_weekly(said: str) -> bool:
    """ "Stop the weekly call with Riya". A reminder every week is another matter."""
    said = in_hindi(said)
    return bool(
        _STOP.search(said)
        and _A_CALL.search(said)
        and not _REMINDER.search(said)
        and repeats_said(said) == "weekly"
    )


def reminder_change(said: str) -> Literal["remove", "move"] | None:
    """What to do with a reminder they have. "Remind me to cancel the milk" is a new one."""
    said = in_hindi(said)
    if not _REMINDER.search(said):
        return None
    if _REMOVE.search(said):
        return "remove"
    return "move" if _CHANGE.search(said) else None


def new_length(said: str) -> int | None:
    """The minutes in "make the call 45 minutes", for a call that is already there."""
    said = in_hindi(said)
    if is_late(said) or _A_NEW_ONE.search(said):
        return None
    if not (_RESIZE.search(said) and _A_CALL.search(said)):
        return None
    if _HALF_HOUR.search(said):
        return 30
    if found := _MINUTES.search(said):
        is_hours = found["unit"][0].casefold() in "hgघ"
        return int(found["number"]) * (60 if is_hours else 1)
    return 60 if _ONE_HOUR.search(said) else None
