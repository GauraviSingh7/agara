"""The app's connections to Postgres."""

import time

from psycopg import AsyncConnection
from psycopg_pool import AsyncConnectionPool

# A check is a trip to the database, so one that worked just now is not checked again.
TRUSTED_SECONDS = 30


class Connection(AsyncConnection):
    # By the clock on the wall, as the other one can stand still while a computer sleeps.
    last_used = 0.0


async def _note_use(connection: Connection) -> None:
    connection.last_used = time.time()


async def _check(connection: Connection) -> None:
    """Replaces connections that died while idle, such as after a database restart."""
    if not 0 <= time.time() - connection.last_used < TRUSTED_SECONDS:
        await AsyncConnectionPool.check_connection(connection)


def make_pool(url: str) -> AsyncConnectionPool:
    """Open it when the app starts, with `async with pool:`."""
    return AsyncConnectionPool(
        url,
        open=False,
        connection_class=Connection,
        # The home screen asks for a few things at once, and opening a connection is slow.
        min_size=3,
        max_size=10,
        check=_check,
        reset=_note_use,
        # Supabase's shared connection (port 6543) does not support prepared statements.
        kwargs={"prepare_threshold": None},
    )
