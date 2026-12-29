"""Reads Punjabi with the rules that are written for Hindi.

The two put their words in the same order, so the few words the rules look for are swapped for their
Hindi twins, and one set of rules serves both. The result is only ever looked at: it must never be
kept, sent or shown, as it is no longer what the person said.
"""

import re
import unicodedata
from functools import lru_cache

from . import bengali

# Punjabi on the left, as many spellings as people use. A "*" stands for the rest of a word.
# Dots below a letter and the mark that doubles one are often left out, so neither is compared.
_TWINS = {
    # Days, and parts of one
    "ਅੱਜ|ਟੁਡੇ": "आज",
    "ਕੱਲ੍ਹ|ਕੱਲ|ਭਲਕੇ|ਟੁਮਾਰੋ": "कल",
    "ਪਰਸੋਂ|ਪਰਸੋ": "परसों",
    "ਸੋਮਵਾਰ|ਮੰਡੇ": "सोमवार",
    "ਮੰਗਲਵਾਰ|ਟਿਊਜ਼ਡੇ": "मंगलवार",
    "ਬੁੱਧਵਾਰ|ਵੈਡਨਸਡੇ|ਵੈੱਡਨੈੱਸਡੇ": "बुधवार",
    "ਵੀਰਵਾਰ|ਥਰਸਡੇ": "गुरुवार",
    "ਸ਼ੁੱਕਰਵਾਰ|ਫ੍ਰਾਈਡੇ|ਫਰਾਈਡੇ": "शुक्रवार",
    "ਸ਼ਨੀਵਾਰ|ਸ਼ਨਿਚਰਵਾਰ|ਸੈਟਰਡੇ": "शनिवार",
    "ਐਤਵਾਰ|ਸੰਡੇ": "रविवार",
    "ਵੀਕੈਂਡ|ਵੀਕਐਂਡ": "वीकेंड",
    "ਸਵੇਰੇ|ਸਵੇਰ|ਮੌਰਨਿੰਗ|ਮਾਰਨਿੰਗ": "सुबह",
    "ਦੁਪਹਿਰ|ਦੁਪਹਿਰੇ|ਦੁਪਹਿਰੀਂ": "दोपहर",
    "ਸ਼ਾਮ|ਸ਼ਾਮੀਂ|ਸ਼ਾਮੀ|ਈਵਨਿੰਗ": "शाम",
    "ਰਾਤ|ਰਾਤੀਂ|ਰਾਤੀ": "रात",
    "ਹੁਣ|ਹੁਣੇ|ਹੁਣੀ": "अभी",
    # The clock, and longer times
    "ਵਜੇ": "बजे",
    "ਤੋਂ ਬਾਅਦ|ਤੋਂ ਬਾਦ|ਤੋਂ ਮਗਰੋਂ|ਮਗਰੋਂ": "के बाद",
    "ਤੋਂ ਪਹਿਲਾਂ|ਤੋਂ ਪਹਿਲੇ": "से पहले",
    "ਬਾਅਦ|ਬਾਦ": "बाद",
    "ਪਹਿਲਾਂ|ਪਹਿਲੇ": "पहले",
    "ਅੱਗੇ": "आगे",
    "ਛੇਤੀ|ਜਲਦੀ": "जल्दी",
    "ਦੇਰ": "देर",
    "ਮਿੰਟ|ਮਿੰਟਾਂ": "मिनट",
    "ਘੰਟਾ": "घंटा",
    "ਘੰਟੇ|ਘੰਟਿਆਂ": "घंटे",
    "ਅੱਧਾ": "आधा",
    "ਅੱਧੇ": "आधे",
    "ਦਿਨ": "दिन",
    "ਹਫ਼ਤੇ|ਹਫ਼ਤਾ": "हफ्ते",
    "ਮਹੀਨੇ|ਮਹੀਨਾ": "महीने",
    "ਸਾਲ": "साल",
    "ਤਾਰੀਖ਼": "तारीख",
    "ਸਮਾਂ|ਸਮੇਂ|ਵੇਲਾ|ਵੇਲੇ|ਟਾਈਮ": "समय",
    "ਹਰ": "हर",
    "ਰੋਜ਼|ਰੋਜ਼ਾਨਾ": "रोज",
    "ਅਗਲੇ|ਅਗਲਾ": "अगले",
    "ਅਗਲੀ": "अगली",
    "ਇਸ|ਏਸ": "इस",
    "ਉਸੇ|ਓਸੇ": "उसी",
    "ਪਿਛਲੀ ਵਾਰ": "पिछली बार",
    "ਦੂਜਾ": "दूसरा",
    "ਦੂਜੇ": "दूसरे",
    "ਤੀਜੇ": "तीसरे",
    "ਚੌਥੇ": "चौथे",
    "ਆਖ਼ਰੀ|ਆਖ਼ਿਰੀ|ਅਖੀਰਲੇ": "आखिरी",
    "ਅਖੀਰ|ਆਖ਼ਰ|ਅੰਤ": "अंत",
    "ਸ਼ੁਰੂ": "शुरू",
    "ਜਨਵਰੀ": "जनवरी",
    "ਫ਼ਰਵਰੀ": "फ़रवरी",
    "ਮਾਰਚ": "मार्च",
    "ਅਪ੍ਰੈਲ": "अप्रैल",
    "ਮਈ": "मई",
    "ਜੂਨ": "जून",
    "ਜੁਲਾਈ": "जुलाई",
    "ਅਗਸਤ": "अगस्त",
    "ਸਤੰਬਰ": "सितंबर",
    "ਅਕਤੂਬਰ": "अक्टूबर",
    "ਨਵੰਬਰ": "नवंबर",
    "ਦਸੰਬਰ": "दिसंबर",
    # Meals, and work
    "ਦੁਪਹਿਰ ਦੇ ਖਾਣੇ|ਦੁਪਹਿਰ ਦੀ ਰੋਟੀ|ਲੰਚ": "लंच",
    "ਰਾਤ ਦੇ ਖਾਣੇ|ਰਾਤ ਦੀ ਰੋਟੀ|ਡਿਨਰ": "डिनर",
    "ਨਾਸ਼ਤੇ|ਨਾਸ਼ਤਾ": "नाश्ते",
    "ਚਾਹ": "चाय",
    "ਕੌਫ਼ੀ|ਕਾਫ਼ੀ": "कॉफी",
    "ਦਫ਼ਤਰ|ਆਫ਼ਿਸ": "ऑफिस",
    "ਕੰਮ": "काम",
    # Yes, no and never mind. "ਹਾਂ" is also "am", which is no yes.
    "ਠੀਕ ਹਾਂ": "ठीक हूँ",
    "ਲੇਟ ਹਾਂ": "लेट हूँ",
    "ਹਾਂ|ਆਹੋ": "हाँ",
    "ਹਾਂਜੀ": "हाँ जी",
    "ਜੀ": "जी",
    "ਠੀਕ|ਓਕੇ": "ठीक",
    "ਨਹੀਂ|ਨਹੀ|ਨਈਂ|ਨਹੀਂ ਜੀ|ਨਾ ਜੀ": "नहीं",
    "ਨਾ": "ना",
    "ਛੱਡੋ|ਛੱਡ ਦਿਓ": "छोड़ो",
    "ਛੱਡ": "छोड़",
    "ਇਲਾਵਾ": "अलावा",
    "ਜਾਣ ਦਿਓ": "जाने दो",
    "ਰਹਿਣ ਦਿਓ": "रहने दो",
    "ਰਹਿਣ": "रहने",
    # Small talk
    "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ|ਸਤ ਸ੍ਰੀ ਅਕਾਲ|ਸਤ ਸ੍ਰੀ ਆਕਾਲ|ਨਮਸਤੇ|ਨਮਸਕਾਰ": "नमस्ते",
    "ਧੰਨਵਾਦ": "धन्यवाद",
    "ਸ਼ੁਕਰੀਆ|ਮਿਹਰਬਾਨੀ": "शुक्रिया",
    "ਵਧੀਆ": "बढ़िया",
    "ਅੱਛਾ|ਚੰਗਾ": "अच्छा",
    "ਬਹੁਤ|ਬਹੁਤ ਬਹੁਤ": "बहुत",
    "ਤੁਹਾਡਾ": "आपका",
    "ਅਲਵਿਦਾ|ਰੱਬ ਰਾਖਾ": "अलविदा",
    "ਫਿਰ|ਫੇਰ": "फिर",
    "ਚਲੋ": "चलो",
    # Calls, and what is done with them
    "ਕਾਲ": "कॉल",
    "ਫ਼ੋਨ": "फोन",
    "ਗੱਲ|ਗੱਲਬਾਤ|ਗੱਲਾਂ": "बात",
    "ਵੀਡੀਓ|ਵੀਡਿਓ": "वीडियो",
    "ਔਨਲਾਈਨ|ਆਨਲਾਈਨ": "ऑनलाइन",
    "ਗੂਗਲ ਮੀਟ": "गूगल मीट",
    "ਮੀਟ ਲਿੰਕ": "मीट लिंक",
    "ਕਰ|ਕਰਾਂ|ਕਰੀਏ": "कर",
    "ਕਰੋ": "करो",
    "ਕਰਨੀ": "करनी",
    "ਕਰਨਾ": "करना",
    "ਦਿਓ|ਦੇ ਦਿਓ|ਦੇਣਾ|ਦੇਵੋ": "दो",
    "ਭੇਜ": "भेज",
    "ਰੱਖ|ਰੱਖੋ": "रखो",
    "ਬਦਲ*": "बदल",
    "ਰੱਦ": "रद्द",
    "ਕੈਂਸਲ": "कैंसल",
    "ਬੰਦ": "बंद",
    "ਹਟਾ*": "हटा",
    "ਵਧਾ*": "बढ़ा",
    "ਲੇਟ": "लेट",
    "ਹੋ": "हो",
    "ਹੋਈ": "हुई",
    "ਗਈ": "गई",
    "ਹੋ ਸਕੀ": "हो पाई",
    "ਚੁੱਕਿਆ": "उठाया",
    "ਕਿਹਾ": "कहा",
    "ਬੋਲਿਆ": "बोला",
    "ਲਿਖਿਆ": "लिखा",
    "ਭੇਜਿਆ": "भेजा",
    "ਬੋਲੋ": "बोलो",
    "ਦੱਸੋ|ਦੱਸ|ਦੱਸਣਾ": "बताओ",
    "ਪੁੱਛ*": "पूछ",
    "ਇਕੱਠੇ|ਇੱਕੋ ਵਾਰ": "एक साथ",
    "ਰੁੱਝਿਆ|ਰੁੱਝੀ|ਰੁੱਝੇ|ਬਿਜ਼ੀ|ਵਿਅਸਤ": "व्यस्त",
    "ਖਾਲੀ|ਵਿਹਲਾ|ਵਿਹਲੀ|ਵਿਹਲੇ": "खाली",
    "ਫ੍ਰੀ|ਫਰੀ": "फ्री",
    "ਕੈਲੰਡਰ": "कैलेंडर",
    # Meeting in person
    "ਮਿਲਣਾ|ਮਿਲਣੀ": "मिलना",
    "ਮਿਲਣ": "मिलने",
    "ਮਿਲਾਂਗੇ": "मिलेंगे",
    "ਮਿਲਦੇ ਹਾਂ|ਮਿਲੀਏ": "मिलते हैं",
    "ਮਿਲੇ": "मिले",
    "ਮੁਲਾਕਾਤ": "मुलाकात",
    "ਘਰ": "घर",
    "ਪੀਣ|ਪੀਣੀ": "पीने",
    "ਫ਼ਿਲਮ": "फिल्म",
    "ਮੂਵੀ": "मूवी",
    "ਦੇਖਣ|ਵੇਖਣ": "देखने",
    "ਘੁੰਮਣ": "घूमने",
    "ਚੱਲੀਏ|ਚੱਲਣਾ|ਚੱਲਾਂਗੇ": "चल",
    "ਜਾਣਾ|ਜਾਈਏ|ਜਾਵਾਂਗੇ": "जा",
    "ਥਾਂ|ਜਗ੍ਹਾ": "जगह",
    "ਪਾਰਕ": "पार्क",
    "ਕੈਫ਼ੇ": "कैफे",
    "ਮੌਕਾ": "मौका",
    "ਖ਼ਬਰ": "खबर",
    "ਪੈਸੇ": "पैसे",
    "ਜਵਾਬ": "जवाब",
    # Reminders, and facts to remember
    "ਯਾਦ ਕਰਾਓ|ਯਾਦ ਕਰਾਉ*|ਯਾਦ ਕਰਾ|ਯਾਦ ਕਰਵਾ*|ਯਾਦ ਦਿਵਾ*|ਯਾਦ ਦਿਲਾ*": "याद दिला",
    "ਯਾਦ ਰੱਖ*": "याद रख",
    "ਰਿਮਾਈਂਡਰ|ਰੀਮਾਈਂਡਰ": "रिमाइंडर",
    "ਨੋਟ": "नोट",
    "ਜਗਾ": "जगा",
    "ਉਠਾ": "उठा",
    "ਜਦੋਂ|ਜਦ": "जब",
    "ਪਸੰਦ": "पसंद",
    "ਅਕਸਰ": "अक्सर",
    "ਹਮੇਸ਼ਾ|ਹਮੇਸ਼ਾਂ": "हमेशा",
    "ਕਦੇ": "कभी",
    "ਭੁੱਲ*": "भूल",
    "ਸੌਂਦੇ|ਸੌਂਦੀ|ਸੌਂਦਾ": "सोते",
    "ਸੌਂ ਜਾਂਦ*": "सो जाते",
    "ਰਹਿੰਦੇ|ਰਹਿੰਦੀ|ਰਹਿੰਦਾ": "रहते",
    "ਪਤਾ": "पता",
    "ਜਨਮਦਿਨ|ਜਨਮ ਦਿਨ": "जन्मदिन",
    "ਸਾਲਗਿਰਾ|ਸਾਲਗਿਰ੍ਹਾ|ਵਰ੍ਹੇਗੰਢ": "सालगिरह",
    # The small words between
    "ਇੱਕ": "एक",
    "ਥੋੜ੍ਹਾ|ਥੋੜਾ": "थोड़ा",
    "ਥੋੜ੍ਹੀ|ਥੋੜੀ": "थोड़ी",
    "ਤੋਂ|ਨਾਲ": "से",
    "ਨੂੰ": "को",
    "ਦਾ": "का",
    "ਦੀ": "की",
    "ਦੇ": "के",
    "ਵਿੱਚ|ਚ": "में",
    "ਤੇ|ਅਤੇ|ਹੋਰ": "और",
    "ਉੱਤੇ": "पर",
    "ਜਾਂ": "या",
    "ਪਰ": "लेकिन",
    "ਕਿ": "कि",
    "ਕੀ": "क्या",
    "ਕੋਈ": "कोई",
    "ਕਿਸ ਨਾਲ|ਕੀਹਦੇ ਨਾਲ": "किससे",
    "ਕਿਸ ਨੂੰ|ਕਿਸਨੂੰ|ਕੀਹਨੂੰ": "किसको",
    "ਕਦੋਂ|ਕਦ": "कब",
    "ਹੈ|ਏ": "है",
    "ਮੈਂ": "मैं",
    "ਮੇਰੀ": "मेरी",
    "ਮੇਰੇ": "मेरे",
    "ਸਾਡੇ": "हमारे",
    "ਅਸੀਂ|ਆਪਾਂ": "हम",
    "ਇਸਨੂੰ|ਇਸ ਨੂੰ|ਇਹਨੂੰ": "इसे",
    "ਵਾਲੀ": "वाली",
    "ਵਾਲਾ": "वाला",
    # Typed in English letters, where it differs from Hindi typed that way
    "sat sri akal|sat shri akal|ssa": "namaste",
    "haanji|hanji": "haan ji",
    "gal karni|gall karni|gal karna|gall karna": "baat karni",
    "gal kar|gall kar|gal ho|gall ho": "baat kar",
    "nu milna|nal milna|naal milna": "se milna",
    "yaad kara*|yaad karva*|yaad diva*": "yaad dila",
    "savere|savere nu": "subah",
    "shaami|shaamin": "shaam",
    "vaje": "baje",
    "aitvaar|aitvar": "itvaar",
    "veervaar|veervar": "guruvaar",
}  # fmt: skip

_GURMUKHI = re.compile("[\u0a00-\u0a7f]+")
_LEFT_OUT = re.compile("[\u0a3c\u0a71]")
_LETTER = r"\w\u0900-\u097f\u0a00-\u0a7f"
# Punjabi meets "to" someone where Hindi meets "with" them, and a day or a place may come between.
_MEETS = re.compile(r"(?<!\S)ਨੂੰ(?=(?:\s+[^\s,.!?।]+){0,6}?\s+ਮਿਲ(?:ਣਾ|ਣੀ|ਣ|ਾਂਗੇ)(?![\u0a00-\u0a7f]))")


def _plain(text: str) -> str:
    """One spelling for each Punjabi word. Other alphabets are left exactly as they are."""
    return _GURMUKHI.sub(
        lambda word: _LEFT_OUT.sub("", unicodedata.normalize("NFD", word[0])), text
    )


_HINDI = {_plain(word): hindi for words, hindi in _TWINS.items() for word in words.split("|")}
# The longest first, so that "ਯਾਦ ਰੱਖ" is not read as its two words.
_KNOWN = re.compile(
    rf"(?<![{_LETTER}])(?:"
    + "|".join(
        f"(?P<w{number}>{re.escape(word).replace(r'\*', f'[{_LETTER}]*').replace(r'\ ', r'\s+')})"
        for number, word in enumerate(sorted(_HINDI, key=len, reverse=True))
    )
    + rf")(?![{_LETTER}])",
    re.IGNORECASE,
)
_BY_NUMBER = [_HINDI[word] for word in sorted(_HINDI, key=len, reverse=True)]


@lru_cache(maxsize=512)
def in_hindi(said: str) -> str:
    """The same words with the Punjabi ones the rules know in Hindi. Only for a rule to look at.

    Bengali is read here too (bengali.py), so that every rule that calls this reads both.
    """
    said = bengali.in_hindi(said)
    if _GURMUKHI.search(said):
        said = _plain(_MEETS.sub("ਨਾਲ", said))
    return _KNOWN.sub(lambda found: _BY_NUMBER[int(found.lastgroup[1:])], said)
