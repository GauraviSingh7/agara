"""Days a place can suit better, by date.

Empty: a date goes in only after someone has read it on an official holiday list (Government of
India or Karnataka), with that page's link beside it. Until then no place gets the festival points.
The names must match the ones written on places.
"""

from datetime import date

FESTIVALS: dict[date, str] = {}
