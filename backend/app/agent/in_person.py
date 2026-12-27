"""Tells a wish to meet in person, "let's meet Riya at a cafe", from a wish to talk.

Agara only plans calls, so it has to say that when someone asked for more. Saying it to someone who
asked for a call would be worse than missing a rare phrase, so the words are few, and any word for
a call wins. English, and Hindi in both scripts.
"""

import re

# Python counts the vowel signs of Hindi as the end of a word, so "\b" won't do.
_START, _END = r"(?<![\w\u0900-\u097f])", r"(?![\w\u0900-\u097f])"


def _words(*patterns: str) -> re.Pattern[str]:
    return re.compile(f"{_START}(?:{'|'.join(patterns)}){_END}", re.IGNORECASE)


_CALL = _words(
    r"call(s|ing)?|phone|video|vc|online|virtual(ly)?|zoom|face\s?time|talk(ing)?|speak|chat|baat",
    r"google\s+meet|gmeet|meet(ing)?\s+link",
    r"कॉल|फ़ोन|फोन|वीडियो|विडियो|ऑनलाइन|बात|गूगल\s+मीट|मीट\s+लिंक",
)

# What else comes to someone with "milna": time, a chance, news, money, an answer.
_COMES = r"(time|waqt|samay|mauka|khabar|paise|jawab|टाइम|समय|वक़्त|वक्त|मौका|मौक़ा|खबर|ख़बर|पैसे|जवाब)"
_OUTING = r"(coffee|chai|tea|lunch|dinner|breakfast|drinks?|a\s+bite)"
_MEETING = _words(
    # Not the app, "set up a Meet", nor someone called Meet. Not "before I meet the doctor",
    # which only says when, nor "meet the deadline".
    r"(?<!\bon )(?<!\bover )(?<!\bvia )(?<!\ba )(?<!\bthe )(?<!\bwith )(?<!\btell )(?<!\bask )"
    r"(?<!\bafter i )(?<!\bbefore i )(?<!\bwhen i )(?<!\bafter we )(?<!\bbefore we )"
    r"meet(?!\s+(the\s+|my\s+|a\s+)?(deadline|target|goal))",
    r"meet[\s-]?up",
    r"in[\s-]person|face[\s-]to[\s-]face",
    rf"(grab|get)\s+(a\s+|some\s+)?{_OUTING}\s+with",
    rf"go(ing)?(\s+out)?\s+(for|to)\s+(a\s+|the\s+)?({_OUTING}|movie|film|walk|drive)\s+with",
    # A person, so not "visit the bank" or "a doctor's visit".
    r"(?<!\ba )(?<!\bthe )(?<!'s )visit(?!\s+(the|a|an|this|my\s+(doctor|dentist|bank))\b)",
    # "Milna" is also how time, news and money come to someone, so it needs "se" before it, as in
    # "Riya se milna hai", with none of those in between.
    rf"(se|से)\s+(?:(?!{_COMES})[^\s,.!?।]+\s+){{0,3}}?(milna|milne|milenge|मिलना|मिलने|मिलेंगे)"
    rf"(?!\s+(ka|ki|का|की)\s+{_COMES})",
    r"(?<!paise )(?<!पैसे )(milte\s+(hain|hai|h)|मिलते\s+(हैं|है))",
    r"(chai|coffee)\s+(pe|par)|(चाय|कॉफ़ी|कॉफी)\s+(पे|पर)",
    r"(film|movie)\s+dekhne\s+(chal\w*|ja\w*)|(ghumne|ghoomne)\s+(chal\w*|ja\w*)",
    r"(फ़िल्म|फिल्म|मूवी)\s+देखने\s+(चल|जा)[\u0900-\u097f]*|घूमने\s+(चल|जा)[\u0900-\u097f]*",
)


def asks_for_call(said: str) -> bool:
    return _CALL.search(said) is not None


def asks_to_meet(said: str) -> bool:
    """`said` is what they asked their agent, without the words to pass on."""
    return not asks_for_call(said) and _MEETING.search(said) is not None
