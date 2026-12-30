# Places

"Find us a place" appears on a plan to meet with no place, between two people who have linked in
the app. Sarvam's web search finds places, and our code checks and picks them. No Google service
is called, no key of Google's is needed, and we keep no list of places of our own.

The finding is in `backend/app/features/places`, and the picking in
`backend/app/features/suggestions`.

## Set it up

It needs `SARVAM_API_KEY`, and our agent made once in that Sarvam account. In `backend`:

    uv run python -m app.features.places.setup_agent

This creates or updates the agent named `agara-places`, deploys it, and prints a line to put in
`.env`, `SARVAM_PLACES_AGENT=...`. Run it again after a change to `setup_agent.py`. Without the ID,
no places are offered. Without `ENCRYPTION_KEY`, a real server suggests nothing and keeps no tastes.

The agent is `sarvam-105b` as a [Sarvam Managed Agent](https://docs.sarvam.ai/managed-agents/overview.md)
with only the web search on, so nothing written on a web page can make it do anything else.
Delivery, booking, review and map sites whose terms forbid copying are blocked in that search.

## What is sent

The city, one or two areas, up to three kinds of place, and "vegetarian", "wheelchair", "halal" or
"jain" when either person needs it. Never a name, a sentence, a time or a memory, and nothing says
which of the two an area or a need belongs to.

The session at Sarvam is deleted once its answer is read, and also after a failure, a timeout or a
cancelled search. A search that takes more than 90 seconds is stopped.

## Where people start from

Each person can say their area and city: up to 60 letters of any script, digits, spaces, commas,
dots and hyphens. It is private to them and encrypted like their needs. No GPS and no distances are
used.

- With both set and the same city, places between the two are searched for. One that stands in
  either area is dropped, as it would all but say where the other person is. Otherwise only
  the asker's area is used, and nobody is told why. The asker never learns whether the other has
  said theirs.
- An asker who has not said is asked first.
- The places found may still hint at the part of the city the other person is in. The screen says so
  before they save it.
- A city is matched as written, spaces and capitals aside. "Bangalore" and "Bengaluru" count as two
  cities.

## What is believed

The AI can make things up, and web pages can say anything. So code trusts only the search results
that come back with the answer:

- A place is kept only if its name stands in a result, word for word, spaces and capitals aside.
- A fact is kept only if its quote stands in a result that names that place.
- Its link must be `https` and one of those results.
- A need counts only when the quote says it, such as "vegetarian" or "wheelchair", with no "not",
  "no" or "limited" beside it. Unknown counts as no.
- Hours are read only when written simply, such as "9am-6pm, closed Friday", and shown as "listed
  as". Otherwise they are unknown: a visit may then only begin between 10 am and 8 pm, and the card
  says to check that it is open.
- A price is read for one person, halving "for two". An unknown price passes only when neither
  person set a ceiling.

This says what a page wrote, not that it is true or still so. A page that lists many places in one
result can lend one place's words to another. Nobody has visited or phoned any of them, so the
screen says "Found on the web by Sarvam AI. Check before you go."

## Cost and limits

- A search takes 30 to 50 seconds and runs behind the answer to the tap. The card reads "looking",
  then holds the places, or says there are none. A restart loses the search, and after 3 minutes the
  card reads "none". It can be tried again.
- Each person can start 6 searches a day, and a pair can be shown 3 sets a day.
- Each search counts Rs 2 against `SARVAM_DAILY_RUPEES` and `SARVAM_DAILY_RUPEES_EACH`. This is an
  estimate: about 60 paise of tokens in our trial, and the rest for web searches, whose price Sarvam
  does not publish. Look at the real bill and change `FIND_PLACES` in `voice/budget.py`.
