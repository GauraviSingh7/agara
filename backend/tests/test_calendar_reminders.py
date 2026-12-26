"""A booked call reminds the asker on their phone too, through Google Calendar."""

import asyncio

from app.calendar.calendars import GoogleCalendars

from .test_calendar_cancel import google, moment, token  # noqa: F401  (google is a fixture)


def test_a_booked_call_pops_up_15_minutes_before(google):  # noqa: F811
    server = google()

    asyncio.run(GoogleCalendars(token).book(moment()))

    [event] = server.events.values()
    assert event["reminders"] == {
        "useDefault": False,
        "overrides": [{"method": "popup", "minutes": 15}],
    }
