"""Tells a wish to meet in person, "let's meet Riya at a cafe", from a wish to talk.

This is the one word rule for it. `outings.py` asks the AI where only when this says yes. Planning a
lunch for someone who asked for a call would be worse than missing a rare phrase, so the words are
few, and any word for a call wins. English, and Hindi, Punjabi and Marathi in both
scripts.
"""

import re

from .twins import in_hindi

# Python counts the vowel signs of Hindi as the end of a word, so "\b" won't do.
_START, _END = r"(?<![\w\u0900-\u097f])", r"(?![\w\u0900-\u097f])"


def _words(*patterns: str) -> re.Pattern[str]:
    return re.compile(f"{_START}(?:{'|'.join(patterns)}){_END}", re.IGNORECASE)


_CALL = _words(
    r"call(s|ing)?|phone|video|vc|online|virtual(ly)?|zoom|face\s?time|talk(ing)?|speak|chat|baat",
    r"google\s+meet|gmeet|meet(ing)?\s+link|(on|over|via)\s+meet|meet\s+(pe|par)",
    r"कॉल|फ़ोन|फोन|वीडियो|विडियो|ऑनलाइन|बात|गूगल\s+मीट|मीट\s+लिंक",
)
# "Let's do it on Meet" is caught above. A "Meet" with a capital that ends the sentence is the app.
_THE_APP = re.compile(r"(?<=\s)Meet\s*[.!?]*$")
# "Move our lunch to Sunday" is about something that is planned already, unless it names a place.
_CHANGING = _words(
    r"move|shift|reschedule|postpone|prepone|cancel|instead|badal\w*|badlo",
    r"(make|push)\s+(it|that)\s+later|बदल[\u0900-\u097f]*",
)
_NAMES_A_PLACE = re.compile(r"(?i:\b(at|near)\s+)[A-Z]|(?i:\bmy\s+house\b|\bke\s+ghar\b)")

# What else comes to someone with "milna": time, a chance, news, money, an answer.
_COMES = r"(time|waqt|samay|mauka|khabar|paise|jawab|टाइम|समय|वक़्त|वक्त|मौका|मौक़ा|खबर|ख़बर|पैसे|जवाब)"
_OUTING = r"(coffee|chai|tea|lunch|dinner|breakfast|drinks?|a\s+bite)"
# "Dinner at 9 pm with Riya". The hour and the day may stand between.
_WHEN_BETWEEN = r"(?:(?:at|on|this|next)\s+[\w:]+\s+(?:(?:am|pm)\s+)?){0,2}"
_HOME = r"(house|flat|place|home)"
_SPOT = (
    r"(places?|cafes?|café|restaurants?|spots?|parks?|jagah|कैफ़े|कैफे|जगह|रेस्टोरेंट|पार्क)"
)
_MEETING = _words(
    # Not the app, "set up a Meet", nor someone called Meet. Not "before I meet the doctor",
    # which only says when, nor "meet the deadline".
    r"(?<!\bon )(?<!\bover )(?<!\bvia )(?<!\ba )(?<!\bthe )(?<!\bwith )(?<!\btell )(?<!\bask )"
    r"(?<!\bafter i )(?<!\bbefore i )(?<!\bwhen i )(?<!\bafter we )(?<!\bbefore we )"
    r"meet(?!\s+(the\s+|my\s+|a\s+)?(deadline|target|goal))",
    r"meet[\s-]?up",
    r"in[\s-]person|face[\s-]to[\s-]face",
    rf"(grab|get)\s+(a\s+|some\s+)?{_OUTING}\s+with",
    # A meal or a film with someone, but "after lunch with the boss" only says when.
    rf"(?<!after )(?<!before )({_OUTING}|movie|film)\s+{_WHEN_BETWEEN}with",
    # Someone's home. "When I get home" is no one's.
    r"my\s+(house|flat)",
    rf"(at|to)\s+(my|her|his|their|[^\s,.!?]+['’]s)\s+{_HOME}",
    r"(mere|hamare|apne)\s+ghar|(ke|के)\s+(ghar|घर)(?!\s+(wal|वाल))",
    r"(मेरे|हमारे|अपने)\s+घर",
    r"see\s+(?:[^\s.!?]+\s+){0,4}?near",
    # Looking for places comes later. Until then the meeting is planned, with the place left open.
    r"(find|suggest)\s+(us\s+)?(a\s+|some\s+)?([^\s.!?]+\s+){0,2}?"
    r"(cafe|café|restaurant|coffee\s+shop|place\s+to\s+(meet|eat))",
    rf"go(ing)?(\s+out)?\s+(for|to)\s+(a\s+|the\s+)?({_OUTING}|movie|film|walk|drive)\s+with",
    # A person, so not "visit the bank" or "a doctor's visit".
    r"(?<!\ba )(?<!\bthe )(?<!'s )visit(?!\s+(the|a|an|this|my\s+(doctor|dentist|bank))\b)",
    # "Milna" is also how time, news and money come to someone, so it needs "se" before it, as in
    # "Riya se milna hai", with none of those in between.
    # Room for a day and a place in between: "se रविवार को ब्लू टोकाई में मिलना".
    rf"(se|से)\s+(?:(?!{_COMES})[^\s,.!?।]+\s+){{0,6}}?(milna|milne|milenge|मिलना|मिलने|मिलेंगे)"
    rf"(?!\s+(ka|ki|का|की)\s+{_COMES})",
    r"(?<!paise )(?<!पैसे )(milte\s+(hain|hai|h)|मिलते\s+(हैं|है))",
    r"(chai|coffee)\s+(pe|par|peen[ei]|peena)|(चाय|कॉफ़ी|कॉफी)\s+(पे|पर|पीने|पीनी|पीना)",
    r"(film|movie)\s+dekhne\s+(chal\w*|ja\w*)|(ghumne|ghoomne)\s+(chal\w*|ja\w*)",
    r"(फ़िल्म|फिल्म|मूवी)\s+देखने\s+(चल|जा)[\u0900-\u097f]*|घूमने\s+(चल|जा)[\u0900-\u097f]*",
    # "Find us a nice cafe", "koi achhi jagah batao". Not "find a time", nor "a place to stay".
    rf"(find|suggest|pick|recommend)\s+(us\s+|me\s+)?(a|an|some|somewhere)\s+(\w+\s+){{0,2}}?{_SPOT}"
    r"(?!\s+to\s+(stay|live|rent|buy))",
    rf"(koi|कोई)\s+(\S+\s+)?{_SPOT}\s+(batao|bataiye|dhundo|dhoondo|dhundho|बताओ|बताइए|ढूँढो|ढूंढो)",
)


def asks_for_call(said: str) -> bool:
    return _CALL.search(in_hindi(said)) is not None


def asks_to_change(said: str) -> bool:
    return _CHANGING.search(in_hindi(said)) is not None


def asks_to_meet(said: str) -> bool:
    """`said` is what they asked their agent, without the words to pass on."""
    if asks_for_call(said) or _THE_APP.search(said):
        return False
    if asks_to_change(said) and not _NAMES_A_PLACE.search(said):
        return False
    return _MEETING.search(in_hindi(said)) is not None
