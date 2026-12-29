"""A plain yes or no to what the agent just proposed. No AI, so a yes is never guessed."""

import re

from .plain_words import known_words
from .punjabi import in_hindi

_YES = {
    "yes", "yeah", "yep", "yup", "ok", "okay", "sure", "haan", "han", "haa", "ha", "ji", "theek",
    "thik", "हाँ", "हां", "जी", "ठीक",
}  # fmt: skip
_NO = {
    "no", "nope", "nah", "nahi", "nahin", "mat", "cancel", "leave", "rehne", "नहीं", "मत", "रहने",
}  # fmt: skip
# Words that may stand next to a yes or a no without changing it.
_ALSO = {
    "great", "good", "perfect",
    "please", "do", "it", "that", "go", "ahead", "send", "thanks", "thank", "you", "hai", "bhej",
    "kar", "karo", "karna", "de", "dijiye", "है", "भेज", "कर", "करो", "दो", "दीजिए", "ना", "na",
}  # fmt: skip


# The answer to "Did you two talk?" and to "Did you two meet?".
_DID_TALK = re.compile(
    r"^\W*(?:(?:yes|yeah|haan|हाँ|हां)\W+)?(?:we\s+(?:talked|spoke|did|met)"
    r"|(?:baat|mula[qk]at)\s+(?:hui|ho\s+ga[yi]*)|(?:hum\s+)?mile(?:\s+(?:the|hain))?"
    r"|(?:बात|मुलाक़ात|मुलाकात)\s+(?:हुई|हो\s+गई)|(?:हम\s+)?मिले(?:\s+थे)?)\W*$",
    re.IGNORECASE,
)
_DID_NOT = re.compile(
    r"^\W*(?:(?:no|nahi|नहीं)\W+)?(?:no\s+answer|we\s+did(?:n['’]t|\s+not)(?:\s+(?:talk|meet))?"
    r"|(?:baat|mula[qk]at)\s+nahi\s+(?:hui|ho\s+pa[yi]*)|(?:phone\s+)?nahi\s+uthaya"
    r"|(?:hum\s+)?nahi\s+mile|(?:हम\s+)?नहीं\s+मिले|(?:बात|मुलाक़ात|मुलाकात)\s+नहीं\s+(?:हुई|हो\s+पाई)"
    r"|(?:फ़ोन\s+|फोन\s+)?नहीं\s+उठाया)\W*$",
    re.IGNORECASE,
)


def is_yes(said: str) -> bool:
    words = known_words(said)
    return bool(words & _YES) and words <= _YES | _ALSO


_NEVER_MIND = re.compile(
    r"^\W*(?:oh\s+|ok(?:ay)?\W+|no\W+)?(?:nvm|never\s*mind|forget\s+(?:it|about\s+it)|not\s+now|leave\s+it"
    r"|(?:chhodo|chodo|jaane\s+do|rehne\s+do)(?:\s+yaar)?|छोड़ो|जाने\s+दो|रहने\s+दो)\W*$",
    re.IGNORECASE,
)


def is_no(said: str) -> bool:
    if _NEVER_MIND.search(in_hindi(said)):
        return True
    words = known_words(said)
    return bool(words & _NO) and words <= _NO | _ALSO


def says_they_talked(said: str) -> bool | None:
    """The answer to "Did you two talk?". None when it is about something else."""
    said = in_hindi(said)
    if _DID_NOT.search(said) or is_no(said):
        return False
    return True if _DID_TALK.search(said) or is_yes(said) else None


def says_cancel(said: str) -> bool:
    return "cancel" in known_words(said)
