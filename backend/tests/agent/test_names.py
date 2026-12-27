"""The same name in English and Hindi letters, and never the wrong relative."""

from uuid import UUID

import pytest

from app.agent.names import in_order, is_name, names_in, one_named
from app.voice.context import Person

NAMES = {
    "Riya": "रिया",
    "Dadi": "दादी",
    "Dada": "दादा",
    "Nana": "नाना",
    "Nani": "नानी",
    "Ajji": "अज्जी",
    "Om": "ओम",
    "Akshat": "अक्षत",
    "Vaishnavi": "वैष्णवी",
    "Gauravi": "गौरवी",
    "Meera": "मीरा",
    "Kabir": "कबीर",
    "Rahul": "राहुल",
    "Anand": "आनंद",
    "Kamla": "कमला",
    "Krishna": "कृष्ण",
    "Priya": "प्रिया",
    "Sandeep": "संदीप",
    "Mausi": "मौसी",
    "Bhaiya": "भैया",
    "Pooja": "पूजा",
    "Zoya": "ज़ोया",
    "Farhan": "फ़रहान",
    "Rani didi": "रानी दीदी",
}
PEOPLE = [Person(UUID(int=n), name, "hi-IN") for n, name in enumerate(NAMES)]
IN_HINDI = [Person(UUID(int=n), name, "hi-IN") for n, name in enumerate(NAMES.values())]


@pytest.mark.parametrize("name", NAMES)
def test_every_name_is_found_in_hindi_and_only_that_one(name):
    said = f"{NAMES[name]} से बात करनी है"
    assert [person.nickname for person in names_in(said, PEOPLE).values()] == [name]
    assert one_named(f"Talk to {name} on Sunday", PEOPLE).nickname == name


@pytest.mark.parametrize(
    ("form", "nickname", "same"),
    [
        ("Daadi", "Dadi", True),
        ("दादीजी", "Dadi", True),
        ("dadi ji", "Dadi", True),
        ("Mira", "Meera", True),
        ("दादा", "Dadi", False),
        ("Nani", "Nana", False),
        ("नानी", "Nana", False),
        ("रीना", "Riya", False),
        ("दी", "Dadi", False),
        ("है", "Riya", False),
    ],
)
def test_sounds(form, nickname, same):
    assert is_name(form, nickname) is same


def test_ordinary_words_are_nobodys_name():
    said = (
        "मुझे कल शाम को पाँच बजे के बाद बात करनी है और दूध लाने की याद दिलाना नहीं हाँ जी ठीक अगली कॉल कब"
        " I want to talk on Sunday and send a message to say hello, please make it later today no"
    )
    assert names_in(said, PEOPLE) == {}


def test_two_people_who_sound_alike_are_not_guessed():
    twins = [Person(UUID(int=1), "Meera", "hi-IN"), Person(UUID(int=2), "Mira", "hi-IN")]
    assert names_in("मीरा से बात", twins) == {}


@pytest.mark.parametrize(
    ("said", "names"),
    [
        ("আমি কবির-এর সাথে কাল আর মীরা-র সাথে কথা বলতে চাই", "Kabir Meera"),  # Bengali
        ("કબીર ને કહેજો અને મીરા ને કહેજો", "Kabir Meera"),  # Gujarati
        ("ನಾಳೆ ಕಬೀರ್ ಜೊತೆ ಮತ್ತು ಮೀರಾ ಜೊತೆ", "Kabir Meera"),  # Kannada
        ("നാളെ കബീറിനോടും സൺഡേ മീറയോടും സംസാരിക്കണം", "Kabir Meera"),  # Malayalam
        ("मला उद्या कबीर-शी आणि मीराशी बोलायचे आहे", "Kabir Meera"),  # Marathi
        ("ମୁଁ କାଲି କବିର ଏବଂ ମୀରା-ଙ୍କ ସହିତ", "Kabir Meera"),  # Odia
        ("ਕਬੀਰ ਨਾਲ ਅਤੇ ਮੀਰਾ ਨਾਲ ਗੱਲ ਕਰਨਾ", "Kabir Meera"),  # Punjabi
        ("நானும் கபீரும் மீராவிடம் பேசணும்", "Kabir Meera"),  # Tamil, "me and Kabir"
        ("నేను రేపు కబీర్‌తో, మీరాతో మాట్లాడాలి", "Kabir Meera"),  # Telugu
        ("நான் நாளைக்கு வரேன்", ""),  # "I", which is not Nana
    ],
)
def test_names_in_every_language_of_the_app(said, names):
    assert " ".join(sorted(p.nickname for p in in_order(said, PEOPLE))) == names


def test_the_order_is_that_of_the_sentence():
    said = "Tell Riya and Anand, and then मीरा, and Riya again"
    assert [p.nickname for p in in_order(said, PEOPLE)] == ["Riya", "Anand", "Meera"]


@pytest.mark.parametrize("name", NAMES)
def test_a_name_saved_in_hindi_is_found_in_both_letters_and_only_that_one(name):
    for said in (f"Talk to {name} on Sunday", f"{NAMES[name]} से बात करनी है"):
        assert [p.nickname for p in names_in(said, IN_HINDI).values()] == [NAMES[name]]


@pytest.mark.parametrize("people", [PEOPLE, IN_HINDI], ids=["english", "hindi"])
def test_ordinary_words_and_times_are_nobodys_name(people):
    said = (
        "मुझे कल शाम को पाँच बजे के बाद बात करनी है और दूध लाने की याद दिलाना नहीं हाँ जी ठीक अगली कॉल कब"
        " I want to talk on Sunday and send a message to say hello, please make it later today no"
        " 5 baje, 7:30 ya 28 tareekh ko ५ बजे !!! ... 👍"
    )
    assert names_in(said, people) == {}


@pytest.mark.parametrize("nickname", ["दादी", "ரியா", "রিয়া", "Dadi"])
@pytest.mark.parametrize("form", ["5", "7:30", "28", "५", "...", "-", ""])
def test_what_has_no_sound_is_never_a_person(form, nickname):
    assert not is_name(form, nickname)


def test_the_same_digits_are_still_equal():
    assert is_name("5", "5")
    assert not is_name("5", "7")


@pytest.mark.parametrize(
    ("form", "nickname", "same"),
    [
        ("Dadi", "दादी", True),
        ("Daadi", "दादी", True),
        ("dadi ji", "दादी", True),
        ("दादीजी", "दादी", True),
        ("Kamla", "कमला", True),
        ("Kamala", "कमला", True),
        ("Krishna", "कृष्ण", True),
        ("Mira", "मीरा", True),
        # Both in Indian letters, a written vowel is never an unwritten "a".
        ("कमल", "कमला", False),
        ("कमला", "कमल", False),
        ("रीना", "रिया", False),
        ("Reena", "रिया", False),
        ("है", "रिया", False),
        ("दी", "दादी", False),
        # Tamil, Bengali and others, said or saved.
        ("Riya", "ரியா", True),
        ("रिया", "ரியா", True),
        ("ரியா", "रिया", True),
        ("Reena", "ரியா", False),
        ("Kabir", "கபீர்", True),
        ("कबीर", "கபீர்", True),
        ("கபீர்", "कबीर", True),
        ("Pooja", "பூஜா", True),
        ("பூஜா", "Pooja", True),
        ("पूजा", "பூஜா", True),
        ("Kabir", "কবির", True),
        ("कबीर", "কবির", True),
        ("কবির", "कबीर", True),
        ("Meera", "మీరా", True),
        ("मीरा", "మీరా", True),
        ("Sandeep", "சந்தீப்", True),
        ("संदीप", "சந்தீப்", True),
        # A doubled letter is said once, in Tamil too.
        ("அஜ்ஜி", "Ajji", True),
        ("Ajji", "அஜ்ஜி", True),
        ("अज्जी", "அஜ்ஜி", True),
    ],
)
def test_sounds_of_names_saved_in_indian_letters(form, nickname, same):
    assert is_name(form, nickname) is same


_GRANDPARENTS = [
    ["Dada", "दादा", "দাদা", "தாதா", "దాదా"],
    ["Dadi", "दादी", "দাদি", "தாதி", "దాది"],
    ["Nana", "नाना", "নানা", "நானா", "నానా"],
    ["Nani", "नानी", "নানি", "நானி", "నాని"],
]


@pytest.mark.parametrize("words", _GRANDPARENTS, ids=[words[0] for words in _GRANDPARENTS])
def test_grandparents_stay_apart_in_every_mix_of_letters(words):
    others = [word for group in _GRANDPARENTS if group != words for word in group]
    for nickname in words:
        assert all(is_name(form, nickname) for form in words)
        assert not any(
            is_name(form, nickname) or is_name(f"{form} ji", nickname) for form in others
        )


@pytest.mark.parametrize(
    ("said", "nickname"),
    [
        ("ரியாவிடம் பேசணும்", "रिया"),
        ("ரியாவிடம் பேசணும்", "ரியா"),
        ("കബീറിനോട് സംസാരിക്കണം", "कबीर"),
        ("கபீரிடம் பேசணும்", "கபீர்"),
        ("मला मीराशी बोलायचे आहे", "मीरा"),
        ("मला कबीरशी बोलायचे आहे", "கபீர்"),
    ],
)
def test_an_ending_is_taken_off_for_a_name_saved_in_indian_letters(said, nickname):
    assert one_named(said, [Person(UUID(int=1), nickname, "hi-IN")]).nickname == nickname


@pytest.mark.parametrize("nickname", ["ओम", "Om"])
def test_a_short_name_is_not_read_off_the_start_of_a_word(nickname):
    assert names_in("ஓம்காரம்", [Person(UUID(int=1), nickname, "hi-IN")]) == {}


@pytest.mark.parametrize("nicknames", [["ரியா", "கபீர்"], ["রিয়া", "কবির"]], ids=["tamil", "bengali"])
@pytest.mark.parametrize("said", ["Tell Kabir and then Riya", "कबीर को और फिर रिया को बताना"])
def test_names_saved_in_another_alphabet_are_found(said, nicknames):
    people = [Person(UUID(int=n), name, "hi-IN") for n, name in enumerate(nicknames)]
    assert [p.nickname for p in in_order(said, people)] == nicknames[::-1]


@pytest.mark.parametrize("name", NAMES)
def test_a_name_kept_in_hindi_is_found_in_english(name):
    people = [Person(UUID(int=n), hindi, "hi-IN") for n, hindi in enumerate(NAMES.values())]
    assert one_named(f"{name} se kal baat karni hai", people).nickname == NAMES[name]


@pytest.mark.parametrize(
    ("form", "nickname", "same"),
    [
        ("Dadi ji", "दादी", True),
        ("दादीजी", "दादी", True),
        ("রিয়া", "रिया", True),
        ("Dada", "दादी", False),
        ("Nana", "नानी", False),
        ("Rina", "रिया", False),
        ("kal", "कमला", False),
    ],
)
def test_sounds_of_a_name_kept_in_hindi(form, nickname, same):
    assert is_name(form, nickname) is same
