"""Adding people from Google Contacts. It goes through the calendar's own Google return address."""

import logging
from dataclasses import asdict
from typing import Annotated
from uuid import UUID, uuid4

import httpx
import jwt
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel

from app.calendar import api as calendar_api
from app.calendar import google_oauth
from app.calendar.tokens import GoogleTokens
from app.features.circle import service as people_service
from app.features.circle.api import People
from app.features.circle.models import PersonIn, PersonOut
from app.features.moments.models import now
from app.voice.context import Context, Owner
from app.voice.errors import Refused
from app.voice.phone import international

from . import CONTACTS_SCOPE, google
from .picks import Picks

log = logging.getLogger("agara.contacts")
router = APIRouter(prefix="/v1/contacts", tags=["contacts"])

# Marks a Google request as an import, so the calendar's return address hands it over here.
PURPOSE = "contacts"


def get_picks(request: Request) -> Picks:
    if not hasattr(request.app.state, "contact_picks"):
        request.app.state.contact_picks = Picks()
    return request.app.state.contact_picks


Held = Annotated[Picks, Depends(get_picks)]


class ContactOut(BaseModel):
    id: str
    name: str
    phone: str | None


class ContactsOut(BaseModel):
    contacts: list[ContactOut]


class AddIn(BaseModel):
    ids: list[str]
    # The language to talk to them in, for everyone who has none of their own in `languages`.
    language: str
    # By contact ID. Dadi may read Hindi and Riya English.
    languages: dict[str, str] = {}


class SkippedOut(BaseModel):
    name: str
    why: str


class AddedOut(BaseModel):
    added: list[PersonOut]
    skipped: list[SkippedOut]
    # Added, but their number had no country code. It is left out: guessing could ring a stranger.
    without_number: list[str]


@router.post("/connect")
async def connect(
    owner: Owner, tokens: calendar_api.Tokens, request: Request, response: Response
) -> calendar_api.GoToOut:
    """Where to send the browser. Google sends it back to the calendar's callback, marked."""
    if tokens is None:
        raise Refused("Google isn't set up on this server yet.")
    browser = uuid4().hex
    state = jwt.encode(
        {"sub": str(owner), "browser": browser, "for": PURPOSE, "exp": now() + calendar_api.LASTS},
        tokens.client_secret,
        "HS256",
    )
    calendar_api.set_browser_cookie(request, response, browser)
    return calendar_api.GoToOut(
        url=google.authorize_url(tokens.client_id, calendar_api.return_to(request), state)
    )


async def finish(
    request: Request, tokens: GoogleTokens, owner: UUID, code: str
) -> str:
    """Called by the calendar's callback for a request marked as an import."""
    if not code:
        return "failed"
    try:
        found = await google_oauth.exchange_code(
            tokens.client_id, tokens.client_secret, calendar_api.return_to(request), code
        )
    except httpx.HTTPError as error:
        log.error("contacts connect failed: %s", type(error).__name__)
        return "failed"
    # The key is used once here and never kept; it runs out by itself within the hour. It is not
    # given back: Google would take that as removing all of Agara's access, the calendar too.
    if CONTACTS_SCOPE not in found.scopes:
        return "incomplete"
    try:
        contacts = await google.read(found.access_token)
    except httpx.HTTPError as error:
        log.error("reading contacts failed: %s", type(error).__name__)
        return "failed"
    get_picks(request).hold(owner, contacts)
    return "ready"


@router.get("")
async def held(owner: Owner, picks: Held) -> ContactsOut:
    """The list from Google, for ten minutes after it was read. Only yours."""
    return ContactsOut(
        contacts=[ContactOut(id=p.id, name=p.name, phone=p.phone) for p in picks.of(owner)]
    )


@router.post("/add")
async def add(ctx: Context, people: People, owner: Owner, picks: Held, body: AddIn) -> AddedOut:
    """Adds only the ones ticked, with the same checks as adding someone by hand. The rest go."""
    chosen = set(body.ids)
    added: list[PersonOut] = []
    skipped: list[SkippedOut] = []
    without_number: list[str] = []
    for pick in picks.of(owner):
        if pick.id not in chosen:
            continue
        phone = international(pick.phone)
        new = PersonIn(
            nickname=pick.name,
            language=body.languages.get(pick.id, body.language),
            phone=phone,
            has_whatsapp=pick.phone is not None,
        )
        try:
            person = await people_service.add(ctx, people, owner, new)
        except Refused as problem:
            skipped.append(SkippedOut(name=pick.name, why=str(problem)))
            continue
        added.append(PersonOut.model_validate(asdict(person)))
        if pick.phone and phone is None:
            without_number.append(person.nickname)
    picks.forget(owner)
    return AddedOut(added=added, skipped=skipped, without_number=without_number)


@router.delete("", status_code=204)
async def throw_away(owner: Owner, picks: Held) -> None:
    picks.forget(owner)

