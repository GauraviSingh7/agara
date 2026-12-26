"""A booked call pops up on both people's phones too, through their own Google Calendars."""

import asyncio

from .test_calendar_booking import calendars, google, moment, seen  # noqa: F401  (google: fixture)

POPUP_15 = {"useDefault": False, "overrides": [{"method": "popup", "minutes": 15}]}


def test_both_calendars_pop_up_15_minutes_before(google):  # noqa: F811
    asyncio.run(calendars().book(moment()))

    # Riya's is her own copy: Google hides an invitation from someone she doesn't know,
    # and wouldn't use the asker's reminders for a guest anyway.
    [om], [riya] = seen(google, "om"), seen(google, "riya")
    assert om["reminders"] == POPUP_15
    assert riya["reminders"] == POPUP_15
