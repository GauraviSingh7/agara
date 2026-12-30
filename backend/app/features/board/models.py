"""What is on the board, and what each of the two people sees of it."""

from datetime import datetime
from typing import Annotated, Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import AfterValidator, BaseModel, Field, StringConstraints

Kind = Literal["film", "book", "outing", "music"]
State = Literal["want", "done"]


def _web_address(link: str) -> str:
    """Another person may tap it, so it is https, and shows where it goes."""
    parts = urlsplit(link)
    if parts.scheme != "https" or not parts.hostname or parts.username is not None:
        raise ValueError("Paste a link that starts with https://")
    if any(letter.isspace() for letter in link):
        raise ValueError("A link has no spaces in it.")
    return link


def _line(shortest: int, longest: int) -> StringConstraints:
    return StringConstraints(
        strip_whitespace=True, min_length=shortest, max_length=longest, pattern=r"^[^\x00]*$"
    )


Title = Annotated[str, _line(1, 120)]
Byline = Annotated[str, _line(0, 120)]
Review = Annotated[str, _line(0, 500)]
DedicatedTo = Annotated[str, _line(0, 60)]
Link = Annotated[str, _line(1, 500), AfterValidator(_web_address)]
# Others' phones load it, so it is only ever from the places that the screens search: Wikipedia and
# Open Library, and for music Apple's and Spotify's own pictures. See
# frontend/src/features/board/covers.ts.
Picture = Annotated[
    str,
    StringConstraints(
        max_length=500,
        pattern=r"^https://((upload|thumb)\.wikimedia\.org/wikipedia|covers\.openlibrary\.org/b/id"
        r"|is\d-ssl\.mzstatic\.com/image/thumb|(image-cdn-[a-z]+\.spotifycdn\.com|i\.scdn\.co)/image)"
        r"/[\w%.,()!'~+/-]+$",
    ),
]


class About(BaseModel):
    """The work itself, as a search finds it."""

    title: Title
    byline: Byline | None = None
    year: int | None = Field(default=None, ge=0, le=3000)
    picture: Picture | None = None


class ItemIn(About):
    kind: Kind
    link: Link | None = None
    # Only for its owner. Otherwise everyone they are linked with sees it.
    is_private: bool = False
    state: State = "want"
    rating: int | None = Field(default=None, ge=1, le=5)
    review: Review | None = None
    # Who it is for, such as "Dadi": free words, not looked up. Whoever sees the item sees this.
    dedicated_to: DedicatedTo | None = None


class ItemOut(ItemIn):
    id: UUID
    # When it went up on the board.
    created_at: datetime


class LinkedPerson(BaseModel):
    """Someone in your circle whom you are linked with."""

    person_id: UUID
    nickname: str


class WatchIn(BaseModel):
    # In your circle.
    person_id: UUID


class WatchOut(BaseModel):
    """When the two of you watch it together on Google Meet."""

    start: datetime
    # None when neither of you has connected Google Calendar, which makes the link.
    join_url: str | None


class MeTooOut(LinkedPerson):
    watch: WatchOut | None


class MineOut(ItemOut):
    # Who would like to do it too.
    me_too: list[MeTooOut]


class TheirsOut(ItemOut, LinkedPerson):
    """Someone else's item, and who they are in your circle."""

    me_too: bool
    watch: WatchOut | None


class BoardOut(BaseModel):
    items: list[MineOut]
    shared: list[TheirsOut]
    # Who sees what you don't keep to yourself.
    linked: list[LinkedPerson]
