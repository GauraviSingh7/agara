"""The language they want their words to arrive in: "tell Riya in Punjabi that I'm late".

Without it, words go in the language that is kept for that person. Code looks for it, as it does for
days and hours, in all the languages that words can be carried into and in all of their alphabets.
"""

import re
import unicodedata

from .plain_words import split_words, without_words

# Each name without its ending, which changes with "in": മലയാളം is Malayalam, മലയാളത്തിൽ in Malayalam.
_NAMES = {
    "en-IN": "english angrezi angreji ingraji अंग्रेज़ी अंग्रेजी इंग्लिश इंग्रजी ਅੰਗਰੇਜ਼ੀ ਅੰਗਰੇਜੀ ਇੰਗਲਿਸ਼ "
    "ইংরেজি ইংলিশ અંગ્રેજી ઇંગ્લિશ ಇಂಗ್ಲಿಷ್ ಇಂಗ್ಲೀಷ್ ഇംഗ്ലീഷ് ଇଂରାଜୀ ଇଂଲିଶ ஆங்கில இங்கிலீஷ் ఇంగ్లీష్ ఇంగ్లీషు ఆంగ్ల",
    "hi-IN": "hindi हिन्दी हिंदी ਹਿੰਦੀ হিন্দি હિન્દી હિંદી ಹಿಂದಿ ഹിന്ദി ହିନ୍ଦୀ இந்தி ஹிந்தி హిందీ హింది",
    "bn-IN": "bengali bangla बांग्ला बंगाली बंगला ਬੰਗਾਲੀ ਬੰਗਲਾ বাংলা বাঙলা બંગાળી ಬಂಗಾಳಿ ബംഗാളി ବଙ୍ଗଳା ବଙ୍ଗାଳୀ "
    "வங்காள பெங்காலி బెంగాలీ",
    "gu-IN": "gujarati gujrati गुजराती ਗੁਜਰਾਤੀ গুজরাটি ગુજરાતી ಗುಜರಾತಿ ഗുജറാത്തി ଗୁଜରାଟୀ குஜராத்தி గుజరాతీ",
    "kn-IN": "kannada कन्नड़ कन्नड ਕੰਨੜ কন্নড় કન્નડ ಕನ್ನಡ കന്നഡ କନ୍ନଡ கன்னட కన్నడ",
    "ml-IN": "malayalam मलयालम मल्याळम ਮਲਿਆਲਮ মালয়ালম મલયાલમ ಮಲಯಾಳ മലയാള ମାଲାୟାଲମ୍ மலையாள మలయాళ",
    "mr-IN": "marathi मराठी ਮਰਾਠੀ মারাঠি મરાઠી ಮರಾಠಿ മറാഠി ମରାଠୀ மராத்தி మరాఠీ",
    "od-IN": "odia oriya ओड़िया ओडिया उड़िया ਉੜੀਆ ਓਡੀਆ ওড়িয়া ઓડિયા ಒಡಿಯಾ ഒഡിയ ଓଡ଼ିଆ ஒடியா ఒడియా",
    "pa-IN": "punjabi panjabi पंजाबी ਪੰਜਾਬੀ পাঞ্জাবি পঞ্জাবি પંજાબી ಪಂಜಾಬಿ പഞ്ചാബി ପଞ୍ଜାବୀ பஞ்சாபி పంజాబీ",
    "ta-IN": "tamil तमिल तमिळ ਤਮਿਲ তামিল તમિલ ತಮಿಳು തമിഴ് ତାମିଲ୍ தமிழ் తమిళ",
    "te-IN": "telugu तेलुगु तेलुगू ਤੇਲਗੂ ਤੇਲੁਗੂ তেলুগু તેલુગુ ತೆಲುಗು തെലുങ്ക് ତେଲୁଗୁ தெலுங்கு తెలుగు",
}  # fmt: skip
# "In", as each alphabet writes it: the first letter of the alphabet, and what follows the name.
_IN = {
    0x0900: r"(?:\s+भाषा)?\s*(?:में|मे|मध्ये)|त|\s+भाषेत",
    0x0980: r"(?:\s+ভাষা)?(?:তে|য়|ে)",
    0x0A00: r"(?:\s+ਭਾਸ਼ਾ)?\s*(?:ਵਿੱਚ|ਵਿਚ|['’]?ਚ)",
    0x0A80: r"(?:\s+ભાષા)?\s*માં",
    0x0B00: r"(?:\s+ଭାଷା)?[\s\u200c]*ରେ",
    0x0B80: r"[\u0b80-\u0bff]*ில்",
    0x0C00: r"[\u0c00-\u0c7f\u200c]*(?:\s+భాష)?లో",
    0x0C80: r"[\u0c80-\u0cff\u200c]*ಲ್ಲಿ",
    0x0D00: r"[\u0d00-\u0d7f\u200c]*ിൽ",
}
_LETTER = r"\w\u0900-\u0d7f"
# "In Tamil Nadu" is a place, and "in Hindi class" a room.
_NO_LANGUAGE = (
    r"(?!\s+(?:nadu|bagh|class|classes|medium|school|exam|exams|test|paper|film|films|movie|movies"
    r"|songs?|cinema|department|literature)\b)"
)


def _plain(text: str) -> str:
    """One way to write the letters that have two."""
    return unicodedata.normalize("NFC", text)


def _phrase(name: str) -> str:
    name = _plain(name)
    if name.isascii():
        return (
            rf"\b(?:in|into)\s+{name}\b{_NO_LANGUAGE}"
            rf"|\b{name}(?:\s+bhasha)?\s+(?:me|mein|mei|main|vich|vichch|wich|madhe|madhye)\b"
        )
    alphabet = ord(name[0]) // 0x80 * 0x80
    # The last sign of the name may change before the ending: தமிழ் is Tamil, தமிழில் in Tamil.
    stem = re.escape(name[:-1]) + (
        f"{re.escape(name[-1])}?"
        if unicodedata.category(name[-1]).startswith("M")
        else re.escape(name[-1])
    )
    return rf"(?<![{_LETTER}]){stem}(?:{_plain(_IN[alphabet])})(?![{_LETTER}])"


_ASKED = {
    language: re.compile("|".join(_phrase(name) for name in names.split()), re.IGNORECASE)
    for language, names in _NAMES.items()
}
# Of these a language is a part, so "I passed in Hindi" and "she sings in Tamil" stay whole.
_ABOUT_A_LANGUAGE = re.compile(
    r"\b(?:speak\w*|spoke|talk\w*|s[iau]ng\w*|writ\w+|wrote|read\w*|learn\w*|stud\w+|teach\w*|taught"
    r"|pass\w*|fail\w*|marks?|scor\w+|good|bad|weak|best|exam\w*|book|film|movie|song|is|are|was|were)"
    r"(?:\s+\w+){0,2}\s*$",
    re.IGNORECASE,
)
_JOINING = re.compile(r"^[\s,:-]*(?:(?:that|ki|कि|की|ਕਿ|કે|যে)\s+)?")
# What may stand with it when it is all they say about an open plan: "no, send it in Punjabi".
_ONLY_WITH = {
    "please", "pls", "plz", "no", "nahi", "ok", "okay", "yes", "send", "it", "this", "that", "say",
    "tell", "write", "translate", "make", "her", "him", "them", "but", "instead", "and", "karo",
    "kar", "do", "bhejo", "bhej", "bolo", "likho", "likh", "bhejna", "isko", "ise", "नहीं", "भेजो",
    "भेज", "दो", "भेजना", "बोलो", "लिखो", "लिख", "इसे", "करो", "कर", "ਨਹੀਂ", "ਭੇਜੋ", "ਭੇਜ", "ਦਿਓ",
    "ਲਿਖੋ", "ਕਰੋ", "ਕਰ", "ਦੱਸੋ", "ਬੋਲੋ", "पाठवा", "पाठव", "नको", "सांगा", "लिहा", "करा", "हे",
}  # fmt: skip


def _first(said: str) -> tuple[str, re.Match[str]] | None:
    found = [(name, match) for name, asked in _ASKED.items() if (match := asked.search(said))]
    return min(found, key=lambda one: one[1].start(), default=None)


def language_asked(said: str, words: str | None) -> tuple[str | None, str | None]:
    """The language, and `words`, which are the ones to pass on, without "in Punjabi" if the AI left
    it at either end of them. Deeper inside it is a part of what they tell."""
    said, plain = _plain(said), words and _plain(words)
    if found := _first(without_words(said, plain)):
        return found[0], words
    if not plain or not (found := _first(plain)):
        return None, words
    language, match = found
    before, after = plain[: match.start()], plain[match.end() :]
    if not before.strip():
        return language, _JOINING.sub("", after).strip() or None
    if not after.strip(" .,!?।") and not _ABOUT_A_LANGUAGE.search(before):
        return language, before.rstrip(" ,") + after.strip()
    return None, words


def without_language(said: str) -> str | None:
    """The same without "in Punjabi", and None if they name no language."""
    found = _first(_plain(said))
    if not found:
        return None
    _, match = found
    before, after = match.string[: match.start()].rstrip(" ,"), match.string[match.end() :]
    return f"{before} {after.lstrip(' ,')}".strip() or None


def is_only_a_language(said: str) -> str | None:
    """The language, when they say nothing else."""
    found = _first(_plain(said))
    if not found:
        return None
    language, match = found
    rest = match.string[: match.start()] + " " + match.string[match.end() :]
    return language if split_words(rest) <= {_plain(word) for word in _ONLY_WITH} else None
