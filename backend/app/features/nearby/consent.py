"""Who nearby is between. Each switches it on for the other, and says they are 18 or older.

Only between two accounts that are linked. Nothing here tells one person what the other has done.
"""

from uuid import UUID

from app.voice.context import Directory
from app.voice.errors import NotFound, Refused


async def account_of(directory: Directory, owner_id: UUID, person_id: UUID) -> UUID | None:
    """The account of someone in the owner's circle. None if they are not linked to one."""
    person = await directory.person(owner_id, person_id)
    if person is None:
        raise NotFound("I can't find that person.")
    return person.user_id if person.user_id != owner_id else None


async def account_to_switch_on(directory: Directory, owner_id: UUID, person_id: UUID) -> UUID:
    other = await account_of(directory, owner_id, person_id)
    if other is None:
        raise Refused("They need the app, and to be linked with you, first.")
    return other


async def has_linked_back(directory: Directory, owner_id: UUID, other_id: UUID) -> bool:
    """Whether the other has the owner in their circle too. Only ever used to decide a match."""
    return any(person.user_id == owner_id for person in await directory.people(other_id))


async def is_still_linked(
    directory: Directory, owner_id: UUID, person_id: UUID, other_id: UUID
) -> bool:
    """Whether someone in the owner's circle is still linked to the account they had before."""
    person = await directory.person(owner_id, person_id)
    return person is not None and person.user_id == other_id
