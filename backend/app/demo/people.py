"""Who is in the demo, and what they have on their calendars and boards. All of it is made up.

The hours leave 11 am, 5 pm and 7 pm free for Aarav and Riya, as `chat/demo.py` has a call and a
question between the two at those times.
"""

from dataclasses import dataclass, field
from datetime import time

from app.calendar.samples import WEEKDAYS, Weekly
from app.core.rhythm import Rhythm
from app.features.board.models import ItemIn

EVERY_DAY = (0, 1, 2, 3, 4, 5, 6)
SATURDAY, SUNDAY = (5,), (6,)
WIKIPEDIA = "https://upload.wikimedia.org/wikipedia/en"
OPEN_LIBRARY = "https://covers.openlibrary.org/b/id"


@dataclass(frozen=True)
class Friend:
    """Someone with the app, linked with the visitor."""

    name: str
    language: str
    gender: str
    week: tuple[Weekly, ...]
    board: tuple[ItemIn, ...]
    # What they asked their own agent to do, as they said it, and the reminder it made.
    says: str
    reminder: str
    # What their agent knows about the visitor.
    note: str
    rhythm: Rhythm = Rhythm.weekly
    # Their agent says yes to the visitor's by itself. Otherwise they are asked, and the visitor
    # can answer as them.
    agrees_alone: bool = True
    # What on the visitor's board they would like to do too.
    me_too: tuple[str, ...] = ()


@dataclass(frozen=True)
class Relative:
    """Someone without the app."""

    name: str
    language: str
    gender: str
    has_whatsapp: bool
    rhythm: Rhythm = Rhythm.weekly


@dataclass(frozen=True)
class Visitor:
    name: str = "Aarav"
    agent_name: str = "Mitra"
    language: str = "en-IN"
    gender: str = "Male"
    week: tuple[Weekly, ...] = ()
    board: tuple[ItemIn, ...] = field(default_factory=tuple)


def film(title: str, year: int, picture: str, **about) -> ItemIn:
    return ItemIn(kind="film", title=title, year=year, picture=f"{WIKIPEDIA}/{picture}", **about)


def book(title: str, byline: str, year: int, cover: int, **about) -> ItemIn:
    picture = f"{OPEN_LIBRARY}/{cover}-L.jpg"
    return ItemIn(kind="book", title=title, byline=byline, year=year, picture=picture, **about)


VISITOR = Visitor(
    week=(
        Weekly("Team stand-up", WEEKDAYS, time(9, 30), time(10)),
        Weekly("Design review", (1, 3), time(14), time(15, 30)),
        Weekly("Gym", (0, 2, 4), time(18), time(19)),
        Weekly("Badminton", SATURDAY, time(8), time(9, 30)),
        Weekly("Lunch with family", SUNDAY, time(13), time(14, 30)),
    ),
    board=(
        film("Zindagi Na Milegi Dobara", 2011, "1/17/Zindagi_Na_Milegi_Dobara.jpg"),
        book("Malgudi Days", "R. K. Narayan", 1982, 7981639, dedicated_to="Nana"),
        ItemIn(kind="outing", title="Sunrise walk at Lodhi Garden"),
        film(
            "Piku",
            2015,
            "9/98/Piku.jpg",
            state="done",
            rating=5,
            review="Called Dadi the minute it ended.",
            dedicated_to="Dadi",
        ),
    ),
)

RELATIVES = (
    Relative("Dadi", "hi-IN", "Female", has_whatsapp=True),
    Relative("Nana", "hi-IN", "Male", has_whatsapp=False, rhythm=Rhythm.fortnightly),
)

RIYA = Friend(
    "Riya",
    "en-IN",
    "Female",
    week=(
        Weekly("Clinic", WEEKDAYS, time(12), time(16)),
        Weekly("Kathak class", (1, 3), time(20), time(21)),
        Weekly("Brunch with Tara", SUNDAY, time(12), time(13, 30)),
    ),
    board=(
        film("Laapataa Ladies", 2023, "5/52/Laapataa_Ladies_poster.jpg"),
        ItemIn(kind="outing", title="Pottery workshop in Hauz Khas"),
        book(
            "The Palace of Illusions",
            "Chitra Banerjee Divakaruni",
            2008,
            2412074,
            state="done",
            rating=5,
            review="The Mahabharata as Draupadi tells it. Read it before we meet!",
        ),
    ),
    says="Remind me tomorrow morning to book the pottery class",
    reminder="Book the pottery class",
    note="Aarav wants to try the wheel at the pottery workshop",
    me_too=("Zindagi Na Milegi Dobara",),
)
KABIR = Friend(
    "Kabir",
    "en-IN",
    "Male",
    week=(
        Weekly("Office", WEEKDAYS, time(10), time(18)),
        Weekly("Band practice", SATURDAY, time(16), time(18)),
    ),
    board=(
        film("The Lunchbox", 2013, "8/81/The_Lunchbox_poster.jpg"),
        ItemIn(kind="outing", title="Street food crawl in Chandni Chowk"),
        film(
            "3 Idiots",
            2009,
            "d/df/3_idiots_poster.jpg",
            state="done",
            rating=4,
            review="Still know every line from our hostel days.",
        ),
    ),
    says="Kal subah guitar strings lene ka yaad dilana",
    reminder="Buy new guitar strings",
    note="Aarav owes me a coffee",
    rhythm=Rhythm.fortnightly,
    me_too=("Sunrise walk at Lodhi Garden",),
)
MEERA = Friend(
    "Meera",
    "hi-IN",
    "Female",
    week=(
        Weekly("College", WEEKDAYS, time(8), time(13)),
        Weekly("Tuition", (0, 2, 4), time(16), time(17, 30)),
    ),
    board=(
        film("Queen", 2013, "4/45/QueenMoviePoster7thMarch.jpg"),
        book("The Namesake", "Jhumpa Lahiri", 2003, 12052),
    ),
    says="कल सुबह लाइब्रेरी की किताब लौटाने की याद दिलाना",
    reminder="लाइब्रेरी की किताब लौटाना",
    note="आरव को आर के नारायण की कहानियाँ पसंद हैं",
    agrees_alone=False,
    me_too=("Malgudi Days",),
)
FRIENDS = (RIYA, KABIR, MEERA)
