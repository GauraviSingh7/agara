"""Reads Bengali with the rules that are written for Hindi, as twins.py does Punjabi and Marathi.

Bengali puts its words in the same order as Hindi, but adds endings to them ("রবিবারে" is "on
Sunday") and writes its own digits. So the digits and the clock are made Hindi first, and then the
few words the rules look for are swapped for their Hindi twins. A "*" stands for the ending. The
result is only ever looked at: it must never be kept, sent or shown.
"""

import re
import unicodedata
from functools import lru_cache

# Bengali on the left, as many spellings as people use. The longest is tried first.
_TWINS = {
    # Days, and parts of one
    "আজ|আজকে|আজই": "आज",
    "কাল|কালকে|আগামীকাল": "कल",
    "পরশু|পরশুদিন": "परसों",
    "সোমবার*": "सोमवार",
    "মঙ্গলবার*": "मंगलवार",
    "বুধবার*": "बुधवार",
    "বৃহস্পতিবার*|বিষ্যুদবার*": "गुरुवार",
    "শুক্রবার*": "शुक्रवार",
    "শনিবার*": "शनिवार",
    "রবিবার*|রোববার*|সানডে": "रविवार",
    "উইকেন্ড*|সপ্তাহান্ত*": "वीकेंड",
    "সকাল*": "सुबह",
    "দুপুর*": "दोपहर",
    "বিকেল*|বিকাল*|সন্ধ্যা*|সন্ধে*": "शाम",
    "রাত*": "रात",
    "এখন|এখনই|এক্ষুনি": "अभी",
    # The clock, and longer times
    "বাজে": "बजे",
    "পরে|পর": "बाद",
    "আগে": "पहले",
    "থেকে": "से",
    "পর্যন্ত": "तक",
    "মিনিট*": "मिनट",
    "ঘণ্টা|ঘন্টা": "घंटा",
    "ঘণ্টার|ঘণ্টায়|ঘন্টার|ঘন্টায়": "घंटे",
    "আধ ঘণ্টা*|আধঘণ্টা*|আধা ঘণ্টা*|আধ ঘন্টা*": "आधे घंटे",
    "দিন": "दिन",
    "সপ্তাহ|সপ্তাহে|সপ্তাহের|হপ্তা": "हफ्ते",
    "মাস|মাসে|মাসের": "महीने",
    "বছর|বছরে|বছরের": "साल",
    "সময়|সময়ে|সময়টা|টাইম": "समय",
    "প্রতি|প্রত্যেক": "हर",
    "প্রতিদিন|রোজ|রোজই": "हर रोज",
    "পরের|আগামী": "अगले",
    "এই": "इस",
    "জানুয়ারি*": "जनवरी",
    "ফেব্রুয়ারি*": "फ़रवरी",
    "মার্চ*": "मार्च",
    "এপ্রিল*": "अप्रैल",
    "মে": "मई",
    "জুন*": "जून",
    "জুলাই*": "जुलाई",
    "আগস্ট*": "अगस्त",
    "সেপ্টেম্বর*": "सितंबर",
    "অক্টোবর*": "अक्टूबर",
    "নভেম্বর*": "नवंबर",
    "ডিসেম্বর*": "दिसंबर",
    # Meals, and work
    "দুপুরের খাওয়ার পরে|দুপুরের খাওয়ার পর|লাঞ্চের পরে|লাঞ্চের পর": "लंच के बाद",
    "রাতের খাওয়ার আগে|ডিনারের আগে": "डिनर से पहले",
    "দুপুরের খাওয়া*|লাঞ্চ*": "लंच",
    "রাতের খাওয়া*|ডিনার*": "डिनर",
    "জলখাবার*|ব্রেকফাস্ট*": "नाश्ते",
    "চা": "चाय",
    "কফি": "कॉफी",
    "অফিস*": "ऑफिस",
    "কাজ*": "काम",
    # Yes, no and never mind. "ঠিক আছি" is "I am fine", which is no yes.
    "ঠিক আছি": "ठीक हूँ",
    "ঠিক আছে": "ठीक है",
    "হ্যাঁ|হ্যা|হুঁ|হুম": "हाँ",
    "ঠিক|ওকে": "ठीक",
    "আচ্ছা": "अच्छा",
    "না|নাহ": "नहीं",
    "থাক|থাক না|ছাড়ো|ছেড়ে দাও|বাদ দাও|বাদ দিন": "रहने दो",
    # Small talk
    "নমস্কার|নমস্তে|হ্যালো": "नमस्ते",
    "ধন্যবাদ|থ্যাংক ইউ": "धन्यवाद",
    "দারুণ|খুব ভালো": "बढ़िया",
    "অনেক|অনেক অনেক|খুব": "बहुत",
    "বিদায়|টাটা": "अलविदा",
    "আবার দেখা হবে|পরে কথা হবে": "फिर मिलते हैं",
    # Calls, and what is done with them
    "কল|কলটা|কলে|কলের|কলটার": "कॉल",
    "ফোন*": "फोन",
    "কথা বলতে চাই|কথা বলব|কথা বলার আছে|কথা বলতে হবে": "बात करनी है",
    "কথা হয়েছে|কথা হল|কথা হলো": "बात हुई",
    "কথা হয়নি|কথা হল না|কথা হলো না": "बात नहीं हुई",
    "ফোন ধরেনি|ফোন ধরেননি|ফোন তোলেনি|ফোন তোলেননি": "फोन नहीं उठाया",
    "কথা": "बात",
    "ভিডিও": "वीडियो",
    "অনলাইন": "ऑनलाइन",
    "গুগল মিট": "गूगल मीट",
    "করে দাও|করে দিন|করে দিও": "कर दो",
    "করো|করুন": "करो",
    "করব": "करूँ",
    "পাঠাও|পাঠিয়ে দাও|পাঠান|পাঠিয়ে দিন": "भेज दो",
    "বদলাও|বদলে দাও|বদলান|বদলে দিন": "बदल दो",
    "সরাও|সরিয়ে দাও|সরান|সরিয়ে দিন|মুছে দাও|মুছে দিন": "हटा दो",
    "বাতিল": "रद्द",
    "ক্যানসেল|ক্যান্সেল": "कैंसल",
    "বন্ধ": "बंद",
    "বাড়াও|বাড়িয়ে দাও": "बढ़ा दो",
    "দেরি হবে|দেরি হচ্ছে|লেট হবে|লেট আছি": "लेट हूँ",
    "ব্যস্ত": "व्यस्त",
    "ফাঁকা|খালি|ফ্রি": "खाली",
    "থাকব|থাকবো": "रहूँगा",
    "ক্যালেন্ডার*": "कैलेंडर",
    # Meeting in person
    "দেখা করতে চাই|দেখা করব|দেখা করতে হবে|দেখা করার আছে": "मिलना है",
    "দেখা হবে": "मिलेंगे",
    "দেখা হয়েছে|দেখা হল|দেখা হলো": "मिले",
    "আমার বাড়ি*": "मेरे घर",
    "বাড়ি*": "घर",
    "সিনেমা*|ফিল্ম*|মুভি*": "फिल्म",
    "দেখতে যেতে চাই": "देखने जाना है",
    "যেতে চাই|যাব|যেতে হবে": "जाना है",
    "জায়গা*": "जगह",
    "পার্ক*": "पार्क",
    "ক্যাফে*": "कैफे",
    "টাকা": "पैसे",
    # Reminders, and facts to remember
    "মনে করিয়ে দিও|মনে করিয়ে দিয়ো|মনে করিয়ে দেবে|মনে করিয়ে দিন|মনে করিয়ে দাও|মনে করাও": "याद दिला",
    "মনে রেখো|মনে রাখবে|মনে রাখুন": "याद रख",
    "মনে পড়ে|মনে পড়ছে": "याद आती है",
    "রিমাইন্ডার*": "रिमाइंडर",
    "নোট": "नोट",
    "পছন্দ": "पसंद",
    "ভালো লাগে": "पसंद है",
    "জন্মদিন*": "जन्मदिन",
    "বিবাহবার্ষিকী*|অ্যানিভার্সারি*": "सालगिरह",
    # The small words between
    "এক|একটা|একটি": "एक",
    "একটু": "थोड़ा",
    "সঙ্গে|সাথে": "से",
    "কাকে": "किसको",
    "কার সঙ্গে|কার সাথে": "किससे",
    "কখন|কবে": "कब",
    "কী|কি": "क्या",
    "আর|এবং": "और",
    "বা|অথবা": "या",
    "কিন্তু": "लेकिन",
    "যে": "कि",
    "যখন": "जब",
    "কোনো": "कोई",
    "আছে": "है",
    "আমি": "मैं",
    "আমাকে": "मुझे",
    "আমরা": "हम",
    "আমার পরের": "मेरी अगली",
    # Typed in English letters
    "kotha bolte chai|kotha bolbo": "baat karni hai",
    "dekha korte chai|dekha korbo": "milna hai",
    "mone koriye dio|mone koriye dao|mone koriye diyo": "yaad dila",
    "sathe|songe": "se",
}  # fmt: skip

_BENGALI = re.compile("[\u0980-\u09ff]+")
# The dot below a letter is often left out, so it is never compared.
_LEFT_OUT = re.compile("\u09bc")
_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_LETTER = r"\w\u0900-\u097f\u0980-\u09ff"
# "৬টায়" is "at 6", "৬টার পরে" "after 6" and "১০টার আগে" "before 10". "৪টে" is said too.
_BEFORE = re.compile(r"(\d{1,2}(?::\d{2})?)\s*টা(?:র)?\s+আগে(?![\u0980-\u09ff])")
_AFTER = re.compile(r"(\d{1,2}(?::\d{2})?)\s*টা(?:র)?\s+পর(?:ে)?(?![\u0980-\u09ff])")
_OCLOCK = re.compile(r"(\d{1,2}(?::\d{2})?)\s*ট(?:া(?:য|র)?|ে)(?![\u0980-\u09ff])")


def _plain(text: str) -> str:
    """One spelling for each Bengali word. Other alphabets are left exactly as they are."""
    return _BENGALI.sub(lambda word: _LEFT_OUT.sub("", unicodedata.normalize("NFD", word[0])), text)


_HINDI = {_plain(word): hindi for words, hindi in _TWINS.items() for word in words.split("|")}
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
    """The same words with the Bengali ones the rules know in Hindi. Only for a rule to look at."""
    if _BENGALI.search(said):
        said = _plain(said.translate(_DIGITS))
        said = _BEFORE.sub(r"\1 बजे से पहले", said)
        said = _AFTER.sub(r"\1 बजे के बाद", said)
        said = _OCLOCK.sub(r"\1 बजे", said)
    return _KNOWN.sub(lambda found: _BY_NUMBER[int(found.lastgroup[1:])], said)
