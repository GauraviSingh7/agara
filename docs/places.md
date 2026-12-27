# Places

A short list of public places in Bengaluru, checked by hand, and a search over it. The code is in
`backend/app/features/places`.

The chat suggests places from this list for two people to meet, with the code in
`backend/app/features/suggestions`. "Find us a place" appears on a plan to meet with no place,
between two people who have linked in the app, and only when some place in the list passes the
rule below. Each sees their own reasons, and can set their own tastes. Without `ENCRYPTION_KEY`,
a real server suggests nothing and keeps no tastes.

## The rule

A place is suggested only when a person has checked, within the last 60 days:

- that it is still open,
- its hours, for all seven days,
- its price,
- whether you can get in without steps.

Nobody has checked any of the 38 places in the list, so today the search returns nothing and the
app should say "I can't suggest places yet". This is meant. There is no switch to show unchecked
places, and none should be added.

A place that passes still counts only what was checked. A "vegetarian" copied from a map reads as
unknown until someone confirms it, and unknown never meets a need.

## Record a check

Run these in `backend`:

    uv run python -m app.features.places.check --list
    uv run python -m app.features.places.check lalbagh

`--list` shows what each place still needs, with the eight to check first on top. Official pages
already say something about those eight, so they are quicker.

The command asks your name, how you checked (`visit`, `phone` or the link of the place's own
page), then one question for each fact. For each:

- **Enter:** you did not check it. Nothing changes.
- **ok:** what is listed is right.
- **?:** you tried and could not tell. The listing is removed.
- Anything else is the new value.

Press Ctrl-C to stop without saving. Then commit the change to
`app/features/places/data/bengaluru.json`. Each fact is one line, with its value, source,
licence, date and checker.

Price bands for one person: 0 free, 1 up to Rs 300, 2 up to Rs 800, 3 more.

## What may be stored

- **Never store anything from District, Google, Zomato or Swiggy.** Link to them only. The same
  goes for Luma and Meetup. The check command refuses their links as a source.
- From a venue's own page, keep the fact and the link. Never copy its text or photos.
- OpenStreetMap facts may be stored with its licence and credit. Its opening hours are often
  wrong, so they never count as a check.
- Ask the place, or go there.

Wherever places from this list are shown, show this credit:

> Contains information from OpenStreetMap, available under the Open Database Licence.
> https://www.openstreetmap.org/copyright

## Search by meaning

This is optional and off, and the app's suggestions don't use it: they are ordered by each
person's tastes, and no search words go into them. To use it in the search, set
`PLACES_EMBEDDER=sarvam` (it uses `SARVAM_API_KEY`) and run on a database with pgvector, such
as Supabase. It only changes the order of what the plain search found.

Only two things are ever sent to be embedded: a public place's own facts, and words from a fixed
list that code picked out of the request. Never a sentence, a name, a memory or a position. The
types in `embed.py` refuse anything else.

Migration `0045_place_vectors.sql` does nothing where pgvector is missing, such as the local and
test databases. A database that gains pgvector later needs a new migration.
