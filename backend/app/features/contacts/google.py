"""Google's side: asking for read access, and reading names and numbers once."""

from urllib.parse import urlencode

import httpx

from app.calendar.google_oauth import AUTH_URL

from . import CONTACTS_SCOPE

CONNECTIONS = "https://people.googleapis.com/v1/people/me/connections"
# Enough for a big family's phone book, without reading forever.
MOST_PAGES = 3


def authorize_url(client_id: str, redirect_uri: str, state: str) -> str:
    """Read-only, and only for now: no refresh token is asked for, and none is kept."""
    params = {
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": CONTACTS_SCOPE,
        "access_type": "online",
        "prompt": "consent",
        "state": state,
    }
    return f"{AUTH_URL}?{urlencode(params)}"


async def read(access_token: str) -> list[tuple[str, str | None]]:
    """(name, number) for each contact with a name. The number Google normalised, if it has one."""
    found: list[tuple[str, str | None]] = []
    page = ""
    async with httpx.AsyncClient(timeout=10.0) as client:
        for _ in range(MOST_PAGES):
            params = {"personFields": "names,phoneNumbers", "pageSize": "1000"}
            if page:
                params["pageToken"] = page
            answer = await client.get(
                CONNECTIONS, params=params, headers={"Authorization": f"Bearer {access_token}"}
            )
            answer.raise_for_status()
            body = answer.json()
            for person in body.get("connections", []):
                names = person.get("names") or []
                name = (names[0].get("displayName") or "").strip() if names else ""
                if not name:
                    continue
                numbers = person.get("phoneNumbers") or []
                first = numbers[0] if numbers else {}
                number = first.get("canonicalForm") or first.get("value") or None
                found.append((name, number))
            page = body.get("nextPageToken", "")
            if not page:
                break
    return sorted(found, key=lambda pair: pair[0].casefold())
