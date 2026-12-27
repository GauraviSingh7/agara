import pytest

from app.agent.in_person import asks_to_meet


@pytest.mark.parametrize(
    "said",
    [
        "Let's meet Riya at a cafe on Saturday",
        "I want to meet Dadi",
        "Can Riya and I meet up this weekend?",
        "A meetup with Riya on Sunday",
        "I'd like to see Riya in person",
        "Grab coffee with Riya on Monday",
        "grab lunch with Nana tomorrow",
        "Let's get dinner with Riya",
        "Go for a movie with Riya on Friday",
        "I want to go for a walk with Dadi",
        "Visit Dadi on Sunday",
        "I should visit my Nani next week",
        "Meet Riya before dinner",
        "Riya se milna hai",
        "Riya se kal shaam ko milna hai",
        "Dadi se milne jana hai",
        "Riya, Sunday ko milte hain",
        "Riya ke saath chai pe Saturday",
        "Riya ke saath film dekhne chalte hain",
        "रिया से मिलना है",
        "शनिवार को नाना से मिलने जाना है",
        "रिया के साथ कल मिलते हैं",
        "दादी के साथ चाय पर",
    ],
)
def test_a_wish_to_meet_in_person(said):
    assert asks_to_meet(said)


@pytest.mark.parametrize(
    "said",
    [
        "Set up a Google Meet with Riya",
        "Send Riya a Meet link",
        "Set up a Meet with Riya on Monday",
        "Can we do it on Meet?",
        "Find a time with Meet on Sunday",
        "Let's meet online",
        "Meet Riya on a video call",
        "A video call over coffee with Riya",
        "Call Riya after lunch",
        "Riya on Sunday before dinner",
        "Call me when you get to the cafe",
        "Find a time to talk with Riya",
        "Meet Riya on the phone",
        "Find a time with Riya after I meet the doctor",
        "Riya on Monday, I have to meet the deadline first",
        "Riya on Sunday, after the doctor's visit",
        "I have to visit the bank, so Riya in the evening",
        "I met Riya yesterday",
        "Riya after my meeting",
        "Riya se baat karni hai",
        "Riya se time mil jaye to",
        "Riya se milne ka time mil jaye",
        "Dadi se khabar mili",
        "Kaam se paise milne hain",
        "Time milte hi Riya se",
        "Riya se video call pe milna hai",
        "रिया से बात करने का मौका मिले",
        "दादी से खबर मिली",
        "रिया से फ़ोन पर मिलते हैं",
        "रिया को कॉल करो",
    ],
)
def test_a_call_is_never_taken_for_a_meeting(said):
    assert not asks_to_meet(said)


@pytest.mark.parametrize(
    "said",
    [
        "Coffee with Riya on Sunday",
        "Dinner at 9 pm with Riya on Friday",
        "Lunch with Dadi at my house",
        "Can I see Riya near the station?",
        "Riya ko mere ghar bulana hai",
        "Dadi ke ghar jaana hai",
        "Riya ke saath chai peeni hai",
        "Riya से रविवार को ब्लू टोकाई में मिलना है",
        "Let's meet at Blue Tokai instead",
        "Find us a nice cafe",
    ],
)
def test_more_ways_to_ask_to_meet(said):
    assert asks_to_meet(said)


@pytest.mark.parametrize(
    "said",
    [
        "Meet me on Meet at 5",
        "Riya se Meet pe baat karni hai",
        "Move the lunch with Riya to Sunday",
        "Riya after lunch with the boss",
        "Call me when I get home",
    ],
)
def test_still_not_a_meeting(said):
    assert not asks_to_meet(said)


@pytest.mark.parametrize(
    ("said", "meets"),
    [
        ("Find a nice place for me and Riya on Sunday", True),
        ("Find us a nice quiet cafe with Riya on Saturday", True),
        ("Suggest a park for Dadi and me", True),
        ("Riya ke saath koi achhi jagah batao Sunday ko", True),
        ("रिया के साथ कोई अच्छी जगह बताओ", True),
        ("find a time for me and Riya", False),
        ("Find a quiet place to call Riya", False),
        ("find me a place to rent", False),
        ("pick a day for Riya", False),
    ],
)
def test_asking_for_a_place_is_asking_to_meet(said, meets):
    assert asks_to_meet(said) is meets
