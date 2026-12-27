# Nearby: "Up for a plan?"

Two people who both press a button learn that they are both up for a plan. It must never become a tracker.

The core is in `backend/app/features/nearby`. It is not connected yet: the app has no address for it, nobody is told of a match in the chat, and nothing deletes expired presses by itself.

## The rules

- Only two accounts that are linked, both ways round. Each switches it on for the other and says they are 18 or older. Either can switch it off.
- A press names a known area ("I'm in Indiranagar till 6") or an H3 cell of resolution 7, about 5 square km, which the phone works out by itself. There is no field for a latitude or a longitude.
- A button press lasts at most 2 hours, and a typed area until midnight at most.
- One press a day and two in any seven days, for each person towards each other person. They are used up whether or not they match, and Stop or switching off gives nothing back. Days are India's for everyone.
- They match if the typed area is the same, or the cells are at most two steps apart, while both presses run. A typed area and a cell never match.
- A match says "You're both up for a plan". Everything else says "No plan yet. I'll suggest something if it lines up."
- Nothing says whether the other has switched it on or pressed.

## What is kept

| Kept | Until |
|---|---|
| Who switched it on for whom | They switch it off, or the account is deleted |
| The area or cell of a press | Stop, a match, or the cleanup after it expires |
| The time a press lasts until | Stop, or the cleanup after it expires |
| The days someone pressed, with no place | Seven days, then the cleanup |

Areas, cells and who pressed are never written to our logs. The request log leaves out every `/v1/nearby` address. Matches are not stored here.

## What can still be learned

No rule removes these. Tell people the first two before they switch it on.

- **A match says you are in the same part of the city.** In simulated Bengaluru, two people up to 3.5 km apart always matched, at 5 km three times in four, and very rarely as far as 7.6 km. In Mumbai the hexagons are smaller and it reaches a little less far. Say "usually within about 5 km".
- **When the message comes says when the other pressed.** A match is made by the second press, so whoever pressed first learns that the other pressed just then. Whoever pressed second learns that the first pressed earlier and said they would still be there. A typed area can have been pressed that morning.
- **A match also shows that the other switched it on.**
- **The phone's word is all we have.** A changed app can send any cell or area. Someone who does can ask "are they near here?" at most twice a week. Each yes is announced to the other as a match, but over many weeks, against someone who presses often and keeps to a few places, it narrows down where they are.
- **Knowing someone helps.** If there are only a few places they could be, one match may tell which.
- **Time taken by the server.** A press that is not switched on by you, or over your limit, returns sooner, which tells you nothing you don't know. A press the other has not answered and one that is too far do the same database work. A match does more, and it says so anyway.
- **We can see it.** Whoever runs the server can read presses while they run, and the days people pressed.
- **Deleted is not gone everywhere.** Database backups and the database's own log of changes can hold a deleted place until they are thrown away. Keep that time short.
- **Other logs.** A hosting service or proxy in front of the app may log request addresses, which include the person pressed for. Turn that off for `/v1/nearby`, or keep it briefly.

## To connect it

1. In `main.py`, after `install_voice`: `api.install(app, service.build(context.directory, pool))`.
2. Add a function to `nearby.on_match` that posts the same message to both of the pair. It must not mention a place, a distance or a time of pressing.
3. Have the scheduler call `service.delete_expired(nearby)` every few minutes.
4. Add the five addresses to `backend/tests/privacy/test_other_users.py`.
