# The chat, voice and the guest page

Om's half. You tell your agent who you want to talk to, typed or spoken. It asks them, and both of you end up with one time. Someone with no app hears your question in their own language on a web page, and taps a time.

```
record ─► POST /v1/thoughts ─► saved, answered at once
                 └─ background: Saaras (words) ─► Mayura (translate) ─► Bulbul (read aloud)
share  ─► POST /v1/thoughts/{id}/link ─► WhatsApp ─► /g/{token} ─► guest replies ─► same pipeline back

chat   ─► POST /v1/chat/messages ─► Saaras (if spoken) ─► Sarvam-105B fills in a form ─► code works out times
                 └─ a plan card ─► yes ─► a "moment" with up to three times
                                            ├─ has the app: a card in their chat ─► tap a time
                                            ├─ WhatsApp only: /g/{token} ─► tap a time
                                            └─ neither: a card for you, with a good time to call
```

- **The real voice never waits for AI.** If Sarvam is down, the link still opens and the voice still plays. In the chat, people tap a name instead.
- **The AI only fills in a form.** Code checks every field, compares the times and asks who is meant when it isn't sure (`app/agent`).
- **Meeting in person** is its own way, next to Google Meet and the phone (`in_person`). A word rule, which reads all 11 languages, decides (`agent/in_person.py`, where any word for a call wins), and only then is a second short form asked where (`agent/outings.py`). The place must be their own words, and "my house" is settled by code, so the other person reads it as your home.
  - A meeting is 90 minutes unless they say, meals are offered at meal hours, and 30 minutes are kept free on both sides. We don't know the real travel time.
  - No agent ever agrees to a meeting by itself, there is no Meet link, and it is never planned every week. Someone who can only be rung gets "call to agree on it".
  - The plan card can change the place, or turn it into a call instead. The guest page says that it is a meeting, and where. The WhatsApp message and its preview never name the place.
  - "Find us a place" suggests places for the two of you, found by Sarvam's web search and checked by code against what that search returned ([places](places.md)). We can't book a table, or check a place you type yourself.
- **A missed call's note says until when you are free** only when your calendar is connected and it is sure (`GET /v1/calls/free-until`, asked as the note opens).
- **Nothing is sent before a yes.** The card shows the exact words, or the voice note and what is said in it.
- **What was said for one person never goes to another**, even if the AI takes a new request for a change to the last one.

## Run it

```bash
cp .env.example .env          # add SARVAM_API_KEY; keep APP_ENV=development
cd frontend && npm install && npm run build
cd ../backend && uv sync
uv run python -m app.voice.check_sarvam                      # one real call to each voice model
uv run python -m app.agent.check_phrases                     # about 210 sentences, 10 minutes and a few rupees. Add everyday, follow_up, memory, several or wishes to run only those
uv run uvicorn app.voice.dev:app
```

- <http://localhost:8000/chat.html> is Om's chat, and <http://localhost:8000/chat.html?as=riya> is Riya's. Open both side by side. Add `&lang=hi` (or `?lang=hi`) for Hindi, `lang=ta` and so on for the others.
- <http://localhost:8000/record.html> records a thought without the chat.

### Keep thoughts after a restart

Without `DATABASE_URL` the demo keeps everything in memory. With Docker running, this gives it a real Postgres:

```bash
docker compose up -d --wait db                               # from the repo's top folder
# in .env: DATABASE_URL=postgresql://postgres:local@localhost:54329/agara
cd backend && uv run python -m app.db.migrate                # again whenever a migration is added
```

On Windows, start the server with `--loop asyncio:SelectorEventLoop`: psycopg's async mode can't use the event loop uvicorn picks there. `app.main` stops with that hint if it's missing; the tests pick the right loop themselves.

`docker compose down` stops it and keeps the data. Adding `-v` deletes the data. Voice files stay in `backend/.local/files`.

`DEMO_DATA=true` starts the app with a chat that is under way between Om, Riya and Dadi. It is free, and added once a day. Only `app.voice.dev`, the voice half on its own, still makes paid calls with it.

While editing the frontend, also run `npm run dev` and open <http://localhost:5173/record.html>. Phones only allow the microphone on `https`, so test on the deployed link.

Tests: `uv run pytest` in `backend`, `npm test` in `frontend`. The database tests are skipped unless you give them a database to wipe:

```bash
docker compose up -d --wait test-db
TEST_DATABASE_URL=postgresql://postgres:local@localhost:55432/agara_test uv run pytest
```

## Plugging it in

### Akshat: app, login and home screen

One call adds every route. Until `current_user` is passed, everyone is refused.

```python
context = build_context(get_voice_settings(), directory=directory, pool=pool)
context.calendars = calendars              # from Gauravi
context.on_ask.append(their_agent)         # from Vaishnavi
install_voice(app, context, current_user=current_user)   # current_user returns the user's UUID
```

- **Home screen:** `<ChatScreen />` from `features/chat` is the whole chat. It needs no props. Put everyone's cards around it, and wrap the app in `<WordsProvider value={appWordsFor(language)}>` for the languages that come with the app. The others are fetched first, as `App.tsx` does with `useAppWords`.
- **Login:** call `setSignedInHeaders` from `voice/http.ts` once with the login header.
- **Database:** `make_pool(url)` in `app/db/pool.py` gives the pool; open it in the app's `lifespan`, as `app/voice/dev.py` does. `python -m app.db.migrate` runs every file in `db/migrations` once, in number order. It is written for Supabase too, but not tried there yet. Use Supabase's direct or session connection. `0001` and `0005` name the foreign keys to add once `people` exists.
- **Other screens:** `/thought/new` can show `<RecordScreen person={...} myName={...} />`. The guest page is its own entry, `guest.html`.
- **Deploy:** serve `frontend/dist` from the same host, and set `PUBLIC_URL` to the public `https` address. Set Sarvam's data retention to 0 days in its dashboard before anyone real records.

### Vaishnavi: people, and the other person's agent

`directory` is a small class with `person`, `people` and `profile` (see `Directory` in `app/voice/context.py`). What each field changes:

| Field | What it does |
|---|---|
| `Person.user_id` | Set once both have agreed to be linked. Requests then go to their own chat, and not by WhatsApp |
| `Person.has_whatsapp` | False for a basic phone. The agent then suggests a time to call them |
| `Person.whatsapp_phone` | "Send on WhatsApp" opens on their chat, so there is nobody to pick |
| `Person.phone`, `Profile.phone` | The number to call. The user's own one is shown to a guest only if they tick it |
| `time_zone` on both | Nobody is offered a call at 3 in the morning |
| `gender` on both, optional | Hindi verbs change with the speaker, and Mayura picks one if we don't say |

Phone numbers need their country code (`+91…`). One without it is ignored, not guessed.

`moments` (`0005_moments.sql`, `features/moments`) is the shared request to talk, with the spec's names and states. The other person gets the times as buttons. Their agent looks first (`features/moments/agents.py`):

- **Before they see it:** times they are busy at are dropped. If none is left, both agents look for others.
- **"None of these":** both calendars are read again and new times are offered, never one that was turned down. This goes on until a time is agreed or the asker's days run out. The asker can then tap "Try later days".
- **Agreeing alone:** only for someone whose person tapped "Let my agent agree" (`agent_allowed`, `0007_agents_agree.sql`), and never while a calendar can't be read.

Someone with no app has no agent, so "none of these" still ends it there. Another agent can be added the same way:

```python
async def their_agent(moment: Moment) -> None:       # called once for each new request
    ...                                              # may it say yes for them, and when are they free?
    await moments.answer(context, moment, start)     # agrees, books the call and tells both people
```

`moment.windows` holds all the time the asker said would do. State `suggesting` means no time is left in it that suits both. Either person can move or cancel a call by telling their agent; the calendar event goes too (`Calendars.cancel`).

### What the chat remembers

`features/chat/recall.py` gathers the last few messages, the calls that are still ahead, and who was talked about last. With it:

- **"I'm busy then, find another time"** moves the call that was just agreed. The agent shows new times that suit both, and the agreed one stands until the yes (`agent/follow_up.py`).
- **"Cancel it"** and **"when is it?"** work the same way. A name they say always wins over the last one talked about.
- **"her", "usse"** mean the person talked about last.
- **"yes" and "no"**, typed on their own, answer what the agent just proposed. That is plain code (`agent/replies.py`).

The AI has to quote the words it took a day or a person from. If they are not in the message, code drops them. Two answers at once can never make two calls.

### Without the AI

`agent/everyday.py` and `features/chat/quick.py` answer everyday things from the words alone, at once and for free, also when Sarvam is down:

- "hi", "thanks" and "bye". An open plan stays open.
- "What did Riya say?" shows the last thing that came from her, and "when is my next call?" the soonest call.
- "Who should I call?" shows the people with no call planned, those they have not talked to for longest first.
- "Cancel the milk reminder" and "move the milk reminder to Monday" find the reminder by its words. If more than one fits, they see the list. Moving one uses the AI once, to read the time.
- "Make the call with Riya 45 minutes" keeps the time if both are free for the rest of it, and Riya is asked again.

### Changing what is there

- **By the clock:** "an hour later", "make it earlier" and "same time on Monday" are worked out in code from when the call, the open plan or the reminder just made is (`agent/shifts.py`). The AI offered later times for "earlier".
- **"I can't do Sunday any more"** never offers Sunday, whatever the AI makes of it.
- **A reminder just made** can be put right: "sorry, not tomorrow, Monday" keeps its hour. "Remind me ..." always makes a new one.
- "Next month", "at the end of January", "after lunch" and "before dinner" are read in code too.

### Different things in one message

"Remind me to buy milk and ask Riya when she's free" gets a card for each (`agent/wishes.py`). The AI is only asked to split a message that looks like more than one kind of wish. Code checks that every part is in their own words and that nothing is left out, or else reads it as one.

### Several people in one message

"Dadi tomorrow and Riya on Sunday" gives a card for each, up to three (`agent/several.py`). When two or more of your people are named, the AI is asked once more: which words are for whom? Each part is then read alone, so nothing said for one can end up with another. Code checks that a part is in their own words and names its own person, and uses plain rules (English and Hindi only) when the answer makes no sense. This works in all 11 languages (`check_phrases several`).

A "yes" to more than one plan sends nothing, as it could mean either: each card has its own button. A voice note about several people is not sent to any of them. There is no shared call for three or more, and the card says so.

### Names

A voice note in Hindi says "रिया", one in Tamil "ரியாவிடம்", and the circle has "Riya". `agent/names.py` matches names by their sound in every Indian alphabet, also with an ending written onto them, and keeps Dada and Dadi, or Nana and the Tamil "நான்" (I), apart. It looks only at the names in each person's own circle. Two people who sound alike are never guessed.

### Said out loud

A voice note is written down first of all, so a spoken "हाँ" or "नहीं" answers what the agent proposed, like a typed one. "Yes" also agrees to a time the other person asked for, if only one is on offer.

### What comes back by itself

- **Reminders** repeat every day, Monday to Friday, every week, month or year (`agent/repeats.py`). The next one is a row of its own, made when this one rings or is ticked off, so a server that was off for a week doesn't catch up on each day. "Stop the medicine reminder" ends it.
- **A birthday** the agent is told, in any of the 11 languages, also becomes a reminder at 9 in the morning of that day, every year. Forgetting it stops that. Its words are then in the `reminders` table too, which is not encrypted.
- **A call every week:** "Dadi every Sunday at 6" (`features/moments/weekly.py`). Once this week's is over, the asker's agent asks for the next one, at the same hour or else another time that day. Nobody is signed up for anything: the other person answers each week, and either of the two can stop it. Someone with no app is only asked after the sender says yes again, as the sender sends the link.
- "Every other day", two days a week, and a call every day can't be done. The card then says that it is only for the next one.

### What the agent remembers about people

"Riya prefers evenings", "Dadi sleeps after 9" or "remember that Nana loves old songs" is kept, in the words it was said (`agent/hear_fact.py`, `features/memories`).

- **It picks better times.** Hours that suit the person come first, and hours that don't are left out, for new plans and for other times. The plan shows which of their words it used. Hours they name in the request matter more, and if nothing else is free the habit gives way. Code works out the hours, not the AI.
- **A new favourite time takes the place of the old one.** Hours that don't suit someone add up.
- **Other facts are kept only when asked**, with a word like "remember", or for a birthday. "Dadi is unwell" is not kept. Notes come back when they ask "what do you know about Dadi?". A birthday also becomes a reminder.
- **Only the person who said it can see it.** The other person never does, but the times they are offered may follow from it.
- **"Forget this"** deletes it for good (`DELETE /v1/memories/{id}`), also from older cards. The message they typed stays in their chat.
- **Encrypted with `ENCRYPTION_KEY`** in the `memories` table. Without a key the agent remembers nothing outside development, and in development it keeps plain text.
- The AI is asked only when the words look like a fact, so most messages cost the same as before.

### A time in a guest's answer

Dadi says "Sunday evening" in her answer, typed or spoken, and the sender's agent offers times then when the sender is free (`agent/hear_time.py`, `features/chat/heard.py`). After a yes they are on the page she already has, also if she had turned down every time. If a call is agreed, it only comes up when that time no longer suits her. The page doesn't tell her that there are new times, so the sender sends the link again.

### Gauravi: calendars, Meet and who to call

`context.calendars` is one small class (see `Calendars` in `app/voice/context.py`):

```python
async def free(self, user_id, windows) -> list[Window]   # the parts of these windows when they are free
async def book(self, moment) -> str | None               # adds the event, and returns its Meet link
```

- `free` is asked when times are offered, and again for both people when one is picked. Return the windows unchanged for someone with no calendar. Calls agreed in the app count as busy already.
- **Both calendars get the call.** Google hides an invitation from someone unknown until they answer its email, and neither accepting it nor importing it over the API changes that. So the other person gets an event of their own with the same Meet link, unless the invitation did show up.
- **A call deleted in Google Calendar** is noticed within about two minutes (`scheduler/deleted_calls.py`). Only the person who deleted it is asked: find another time, cancel, or keep it and put it back. Google marks their own deleted event `cancelled`, and a deleted invitation `declined`. A call that is dragged to another time in Google is not noticed.
- `book` runs once for each agreed moment. If it fails, the time stands and the card asks for a pasted Meet link.
- **To put something in someone's chat**, such as a suggestion to call: `tell(context, user_id, card, about, event)` in `features/chat/inbox.py`. `CallCard(person_id=..., best_time=...)` shows a Call button.
- **Pull request 3 and this branch both have `features/chat/api.py` and `app/agent/`.** Keep this branch's, and drop `agent/loop.py`, `agent/prompts` and `TalkScreen.tsx`.
- **Nobody answered a call:** open `<RecordScreen person={...} myName={...} missedCall={{ freeUntil }} />`. It suggests a line to say, such as "I'm free till 9 pm. Call me when you can." `freeUntil` is a `Date`, and optional.
- **MCP `connect` server:** has `list_circle` and `send_thought`. Give it the actions table as `Approvals`, and approve a confirm card with `send_thought_details(...)`.

```python
server = build_connect_server(context, approvals, ToolTokens(signing_key))
app.mount("/mcp/connect", connect_app(server, public_url))   # and run server.session_manager.run() in lifespan
```

## A guest's yes, and taking it back

- **Before the microphone or the text box opens**, the page says who gets the answer, that Sarvam writes it down, and that it is kept until they delete it. They are asked on each visit, as a link that is passed on may be opened by someone else.
- **The server refuses an answer without `agrees=true`**, and keeps when they agreed (`thoughts.agreed_at`). Tapping a time needs no yes, as nothing is recorded.
- **"Delete my answer"** (`DELETE /v1/guest/{token}/reply`) removes everything answered through that letter: recordings, words, translations and read-aloud audio. It also works once the link has expired or was cancelled. A time they chose stays.
- **The sender can delete a thought too** (`DELETE /v1/thoughts/{id}`), with the answers to it and its links. A letter that holds a coming call for someone with no app stays until the call is off.
- **Deleting a whole person or account** is not built. It can use `thoughts.service.delete(ctx, thought)`, which takes the files along. `Files.delete_folder` only accepts the folder of one thought.
- **Not done yet:** a native speaker has to check the nine drafts below, and a lawyer should read them all.

## The page's words in other languages

English and Hindi are what people see on the guest page. The other nine languages are drafts written by an AI (`frontend/src/voice/words/guest`), each in a file of its own that is fetched only for someone who reads it. Each says `isChecked: false`, so people still read English.

- **To try the drafts:** `npm run dev`, or `VITE_DRAFT_LANGUAGES=true npm run build`.
- **To have them checked:** hand out [translation-check.md](translation-check.md). `npm run translation-sheet` makes it again from the files.
- **To switch one on:** change `isChecked: false` to `true` in its file, and build.
- The WhatsApp message, preview and invite are in all 11 languages, in `backend/app/voice/messages.json`.
- The app itself is in all 11 languages. Bengali, Marathi and Punjabi come with it (`voice/words/bn.ts` and so on, and a part of each feature's `words.ts`). Gujarati, Kannada, Malayalam, Odia, Tamil and Telugu are each one file in `voice/words/app`, fetched only for someone who reads it. All take the lines they share with the guest page from `words/guest`, so a correction there reaches both. An AI wrote them, and no native speaker has checked them. The first drafts of those six are Sarvam-105B's.
- "Tell Riya in Punjabi that I'm late" sends it in Punjabi just this once, in any of the 11 languages (`backend/app/agent/language_asked.py`). The card names the language before the yes. A guest page keeps its buttons in the person's own language.
- The rules that need no AI read every language by swapping its words for their Hindi twins (`backend/app/agent/twins.py`, with the words in a file for each language). That copy is only looked at, and never kept or sent.

To see how Sarvam translates what families send, `uv run python -m app.voice.check_translations ta` (in `backend`, any language code) writes 60 sentences and their translations to `backend/.local` for someone to mark. It makes paid calls, a few rupees a language.

## Privacy of phone numbers

- The sender's number is off for every new link, and the sender ticks it on. Anyone holding that link can then see it, and the screen says so.
- It is never in the link, the WhatsApp preview or the request log. Cancelling the link hides it.
- The `connect` MCP server never returns anyone's number.

## What Sarvam costs

| Step | Price | Typical |
|---|---|---|
| Understanding a sentence | ₹10 in, ₹25 out per million tokens | 1 to 2 paise |
| Listening to a voice note | ₹0.49 a minute | up to 25 paise |
| Translating and reading aloud | ₹2 each per 1,000 letters | about ₹1.60 for a 30-second note |
| Finding places ([places](places.md)) | tokens as above, and web searches | counted as ₹2 |

[Prices](https://docs.sarvam.ai/api/pricing) are before GST, from 25 December 2026. `SARVAM_DAILY_RUPEES` stops all calls for the day once it is reached, and `SARVAM_DAILY_RUPEES_EACH` those of one person. A guest's answer counts for whoever sent the link. The count is ours, made before each call, so Sarvam's own bill can differ slightly.

### A busy minute, and a slow model

Sarvam [limits calls a minute](https://docs.sarvam.ai/api/getting-started/rate-limits) for each account, and each API has a limit of its own. So `voice/queue.py` keeps a line for each, in the one process that runs the app. In any 60 seconds it starts at most 55 to understand, 55 to translate, 140 to write words down and 140 to read aloud, a little under pay as you go. On a higher plan, `SARVAM_CALLS_A_MINUTE` replaces all four.

- Someone speaking in the chat is written down before notes that are already sent, which still get at least one turn in five.
- Nobody waits in line longer than 6 seconds to be understood, or 20 for the rest. Then it is "busy", shown like any other time Sarvam did not answer.
- After a 429, everyone using that API holds back briefly, for as long as `Retry-After` says, up to 10 seconds.
- `SARVAM_BACKUP_MODEL` is asked once, for up to 4 seconds, when Sarvam-105B times out or has a server error. Only Sarvam's own models are accepted. It is empty by default: the smaller `sarvam-30b` has been removed.

## Where this differs from the documents

| Document | Here | Why |
|---|---|---|
| Requirements: guest links last 48 hours | 7 days, set by `GUEST_LINK_DAYS`, or a day after the last time on offer | The technical spec says 7 days for thoughts |
| Spec: the listener returns start and end times | It returns a day, a part of the day and clock times, and code works out the rest | An AI can misread a date or invent one |
| Spec: Gemini as a second try | Not used. The agent asks who is meant instead | One key and one price less, for now |
| Spec: `POST /uploads` first | The file goes with `POST /v1/thoughts` | One step less on a weak connection |
| Spec: Saaras `mode=codemix` | `transcribe` | On the real API, English words inside Hindi made Mayura change the meaning |
| Spec: Mayura `modern-colloquial` | Only into Indian languages; `formal` into English | The everyday style was looser with meaning into English |
| Plan: `api/thoughts`, `api/guest` | `features/thoughts`, `features/guest` | The repo's own layout |
| Spec: a `thoughts` row has one file | Also holds translation, read-aloud and reply fields | Replies use the same pipeline |

## Not built

- Bulbul audio is kept with the thought, and not removed after 7 days.
- The app's interface is in all 11 languages. The guest page is in English and Hindi until the other drafts are checked. Thoughts can be carried into all 11 languages.
- A voice note goes to the other person exactly as it was spoken to the agent. "Tell him I got the job" stays "tell him".
