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
