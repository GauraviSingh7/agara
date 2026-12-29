# Agara

**A little help to keep talking to the people you love.**

Life gets busy. The call with Dadi slips to next week, and Riya's birthday sneaks up on you. Agara is a small, kind helper: tell it who you miss, and it finds a time that suits you both. Then you just pick up the phone.

**Live at [agara-demo.fly.dev](https://agara-demo.fly.dev).** [Try it in five minutes](#try-it-in-five-minutes), or read [the five questions](#the-five-questions).

<!-- Demo video link goes here -->

![Agara's first page: "Talk to the people you love"](docs/screenshots/landing.jpg)

> **You:** "Dadi se kal shaam baat karni hai."
>
> **Agara:** finds up to three times tomorrow evening when you're both free, and shows you what it will send. Nothing leaves before you say yes.
>
> **Dadi:** gets a WhatsApp link from you, hears your words in Hindi, and taps the time that suits her. No app, no account.
>
> **You both:** turn up for the call.

## Try it in five minutes

**The quickest way, with no sign-in:** open [agara-demo.fly.dev/demo](https://agara-demo.fly.dev/demo). You are Aarav, with a full week, a board and five people: Riya, Kabir and Meera have the app, Dadi only has WhatsApp, and Nana has a basic phone. Press **What to try** at the top for lines to send:

- Ask for a call with Kabir. The two agents compare calendars, and his agrees by itself.
- Ask Meera, then switch to **Meera** at the top and answer, in Hindi.
- Ask for Dadi, get her link and open it, to hear and answer it as she would.
- On **Board**, watch a film with Riya. On **Explore**, see what your friends put up.

Everyone in it is made up, each visitor gets their own copy, and nothing is kept. The calendars are samples, so **Join the call** opens a page of ours in place of Google Meet.

**With your own account**, on [agara-demo.fly.dev](https://agara-demo.fly.dev):

1. Press **Continue with Google**.
2. Name your agent, tick the Sarvam box and press **Start talking**.
3. Press **Add someone** and add a person you'd like to talk to, such as Dadi, who has WhatsApp.
4. Ask for a call, typed or spoken.
5. Say yes, get the WhatsApp link and open it in a private window, as that person would.
6. Pick a time there.
7. Go back to your chat and see the agreed time.

Connecting Google Calendar is optional, in Settings. Google will say "Google hasn't verified this app": press **Advanced**, then **Go to** the app.

**To see two people who both have the app**, run it on your own computer. Follow [Run it](#run-it) with a Sarvam key, and use the two demo accounts, Om and Riya. No Google sign-in is needed. Ask for Dadi to get a guest link, or for Riya to answer from a second tab. On the deployed app, two people can link their own accounts: choose someone on Home and tap **Link with** under their name.

In Om's chat, try:

- "I'd like to call Dadi tomorrow morning"
- "Dadi ko kal shaam phone karna hai"
- "Remind me to buy milk tomorrow and ask Riya when she is free on Sunday"

## The five questions

### Does it work?

Yes, from adding a person to an agreed call, through the guest link or between the two demo accounts. The paths are tested in [test_chat.py](backend/tests/chat/test_chat.py) and [test_dadi_picks_a_time.py](backend/tests/chat/test_dadi_picks_a_time.py), with a stand-in for Sarvam.

### How deeply does it use Sarvam?

It is how Agara listens, understands and speaks.

| Model | What it does here |
|---|---|
| `sarvam-105b` | Fills in a form from what you say: who, when, what to pass on, what to remember. Also splits a message that holds several wishes |
| `saaras:v4` | Writes down voice notes and spoken requests |
| `mayura:v1` | Translates your words into the other person's language |
| `bulbul:v4-flash` | Reads them aloud |

The AI only fills in the form. Code, not the AI, checks every field and works out the times. See [sarvam.py](backend/app/voice/sarvam.py), [pipeline.py](backend/app/voice/pipeline.py) and [app/agent](backend/app/agent).

### Is it useful?

"Call home more often" is an easy New Year resolution to make, and to drop. The hard part is often finding a time, and remembering. Agara finds the time, reminds you, and suggests who to call without counting the days.

### Is it original?

Two people's free time is matched by their two agents: each looks after its own person's hours and calendar, and when no time on offer suits both, they look for more ([agents.py](backend/app/features/moments/agents.py)). And the other person needs no app and no account.

| They have | What happens |
|---|---|
| Agara | The question arrives in their own chat |
| Only WhatsApp | You send them a link. They hear your voice, read and hear it in their own language, and tap a time |
| Neither | You get a good time to call them, and a reminder with a Call button. Name the time yourself, and it goes into your Google Calendar too |

### Is it polished?

You type or speak, and nothing is sent before a yes. The screens are in all 11 languages it can translate, and the guest page is made for a phone. The pictures below show it, [Run it](#run-it) sets it up, and [how it works](docs/voice-guest.md) goes deeper.

## What it can do

### Just say who you miss

Type or speak to your agent, in any of the 11 languages or a bit of each. It shows what it understood, and asks before sending anything to anyone.

![Om's chat: a time asked of Dadi, and a call agreed with Riya](docs/screenshots/chat.png)

### It finds a time that suits you both

Your agent looks at your free time, keeps to your quiet hours, and offers up to three times. When the other person has the app, the two agents look together until a time suits both of you. Connect Google Calendar, and the agreed call goes into both calendars with a Meet link.

### Family with the app get it in their own chat, in their own language

![Riya's chat on a phone, in Hindi: the call with Om is agreed](docs/screenshots/riya-phone.png)

### Dadi doesn't need the app

You send her a link on WhatsApp. It reads your words aloud in her language, and lets her tap a time or reply by voice. Its buttons are in Hindi or English for now. It asks before recording, and she can delete her answer.

![Dadi's page on a phone, in Hindi: three times to choose from, and a voice or written reply](docs/screenshots/dadi-phone.png)

### It remembers the little things

Say "Riya prefers evenings", and it picks evening times for her from then on. Say "Riya's birthday is on 4 March", and it reminds you every year. Only you see what it remembers, and "Forget this" removes it. It's kept encrypted, except the words of a birthday reminder.

### Gentle nudges, never guilt

At most one suggestion a day, at a free moment and outside your quiet hours: "a good moment to call". It never counts the days. After a call, it asks "Did you two talk?", and that's all.

### Reminders and weekly calls

"Remind me to call Nana every Sunday at 6 pm." "Dadi every Sunday at 6." Move or cancel a call or a reminder just by saying so, like "I'm busy then" or "Cancel the milk reminder".

### Everyone in one place

Your people, your next call and your reminders, around the chat.

![Om's home: "Who would you like to talk to?", the next call with Riya, and his people](docs/screenshots/home.png)

### Private by design

Nobody else sees your calendar: the other person only gets the times on offer. Memories and calendar sign-ins are encrypted. Sarvam AI, in India, helps understand and translate. The data is kept in Singapore. Read the [privacy page](https://agara-demo.fly.dev/privacy.html).

## What works today

Real phones are being tried next.

| Part | State |
|---|---|
| Chat that understands a typed or spoken request, in all 11 languages | Works |
| The whole app in all 11 languages | Works. The words were written by an AI, and no native speaker has checked those beyond English and Hindi yet, so the guest page shows the other nine English |
| Voice notes, written down, translated and read aloud in 11 languages | Works |
| Web page for someone with no app: listen, answer, pick a time, call back. It asks before recording, and they can delete their answer | Works, in English and Hindi |
| Moving or cancelling a call by saying so, such as "I'm busy then" or "an hour later" | Works |
| Different things in one message, such as a reminder and a call, with a card for each | Works |
| Remembering what you say about people, and picking times that fit it. Private to you, and one tap forgets it | Works, in English and Hindi |
| Reminders in the chat, once or every day, week, month or year. Birthdays too. You can put right one you just made | Works |
| A call every week, such as "Dadi every Sunday at 6". The other person says yes each time | Works |
| Google Calendar: ask what you have planned, only offer times you are free, and make Meet links | Works between two real accounts. An agreed call goes into both calendars |
| Who to call next: one suggestion a day, and "Did you two talk?" after a call | Works between the demo accounts. Keeps to how often you'd like to talk to each person, and to your Google Calendar if you connect it |
| Free now | On Home, Om and Riya can each share up to 30 minutes with the other. Only the time they both have free shows up, and either can stop. Try it in two tabs outside quiet hours. |
| Google login, and setting up your own agent: its name, your language and quiet hours | Works, live |
| Both agents looking in both calendars until a time suits, and agreeing alone once you allow it | Works between the demo accounts, not tried with two real calendars |
| A public address, with the data in Postgres on Supabase | Live in Singapore, see [docs/deploy.md](docs/deploy.md) |
| Linking two accounts: an invite that works once, a yes from both, and unlinking at any time | Works, in English and Hindi. Tried with two new accounts on one computer, not yet with two Google sign-ins |
| Board and Explore: the films, books and outings you'd like to get to, with stars and a review once you're done. Everyone you're linked with sees them in Explore, except what you keep to yourself. They tap "Me too", and one tap books a film: the agent picks the first evening that suits both, and both get the Google Meet link in their chat and calendar. For anything else, one tap writes "find a time" in the chat | Works, in English and Hindi. Posters and covers come from Wikipedia and Open Library: your browser asks them, with only the title. Letterboxd, Goodreads and District are only linked to: nothing is read from them |
| Adding people from Google Contacts: you tick who, and choose each one's language | Tested with a stand-in for Google |
| Adding your own people, changing and removing them: name, language, WhatsApp or only a phone, and how often you'd like to talk | Works, in English and Hindi |

### Not built yet

- Phone notifications.
- Places to meet on the public address. Finding them with Sarvam's web search is built and tested with a stand-in, and needs setting up first: see [docs/places.md](docs/places.md).

## Run it

You need:

- [uv](https://docs.astral.sh/uv/), which installs the right Python for you
- [Node](https://nodejs.org/) 22.12 or newer
- A [Sarvam](https://www.sarvam.ai/) API key, to understand and translate what people say. It runs without one too, see below
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), only if you want the data kept after a restart

### 1. Get the code and the settings

```bash
git clone https://github.com/vaishnaviandom/agara.git
cd agara
cp .env.example .env          # Windows PowerShell: Copy-Item .env.example .env
```

Open `.env` and put your key after `SARVAM_API_KEY=`. Leave `APP_ENV=development` and `SUPABASE_URL` empty: that gives the two demo accounts, Om and Riya.

### 2. Build the screens

```bash
cd frontend
npm install
npm run build
```

### 3. Start the server

```bash
cd ../backend
uv sync
uv run uvicorn app.main:app
```

Wait for `Uvicorn running on http://127.0.0.1:8000`.

### 4. Try it

1. Open <http://localhost:8000> in two browser tabs.
2. Press **Try it as Om** in one and **Try it as Riya** in the other.
3. In each, give the agent a name, tick the Sarvam box and press **Start talking**.
4. In Om's chat, type or say "Riya se kal shaam baat karni hai". Om's agent shows what it understood and asks before sending.
5. Say yes. Riya's tab gets the question with a few times, and she taps one. Both chats show the agreed call.

To see the page for someone with no app, ask Om's agent for a call with Dadi instead. Dadi only has WhatsApp, so her card gives a link: copy it and open it in a private window.

### Keep the data after a restart

Without a database everything is forgotten when the server stops. With Docker Desktop running:

```bash
docker compose up -d --wait db                  # from the repo's top folder
```

In `.env`, set `DATABASE_URL=postgresql://postgres:local@localhost:54329/agara`. Then, in `backend`:

```bash
uv run python -m app.db.migrate                 # again whenever a migration is added
uv run uvicorn app.main:app                     # Windows: add --loop asyncio:SelectorEventLoop
```

On Windows the server stops with that hint if the flag is missing: Postgres needs that event loop, and Windows doesn't use it by default. `docker compose down` stops the database and keeps the data. Adding `-v` deletes it.

### Good to know

- **Without a Sarvam key** it still runs. Voices play, but nothing is understood or translated, so you tap a name instead.
- **Sarvam costs money.** All calls stop at ₹50 a day, and at ₹15 for one person. Change `SARVAM_DAILY_RUPEES` and `SARVAM_DAILY_RUPEES_EACH` in `.env`.
- **For a chat that is already under way**, set `DEMO_DATA=true`. It is free, and added once a day.
- **While changing the screens**, also run `npm run dev` in `frontend` and open the address it prints. Run `npm run build` again before using port 8000.
- **This demo can't run on a public address.** Anyone could open it as Om or Riya, so the app refuses to start when `PUBLIC_URL` is one. To put it online, use Google login below and [docs/deploy.md](docs/deploy.md).

### Use Google login instead

1. Make a [Supabase](https://supabase.com/) project.
2. In Google Cloud, make an OAuth client of type "Web application". Its redirect address is `https://<your project>.supabase.co/auth/v1/callback`. While the consent screen is in testing, add each person as a test user. For a public address, publish it instead, as in [docs/deploy.md](docs/deploy.md#publish-the-app-so-anyone-can-sign-in).
3. In Supabase, under Authentication, turn on the Google provider with that client's ID and secret. Under URL Configuration, allow `http://localhost:8000/`, and later the public address.
4. Under JWT Keys, check that the project signs with an asymmetric key (ES256 or RS256). The older shared secret is refused.
5. Fill in `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_KEY` and `DATABASE_URL` in `.env`, then run `uv run python -m app.db.migrate` in `backend`.

A new account starts with nobody in it. Press **Add someone** on the home screen.

### Connect Google Calendar

1. In the same Google Cloud project, turn on the **Google Calendar API**.
2. In the OAuth client from above, add a second redirect address: `http://localhost:8000/v1/calendar/callback`. For a public address, add that one too, with your own `PUBLIC_URL` in front.
3. Put the client's ID and secret in `.env` as `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`, and restart.
4. Open Settings in the app and press **Connect Google Calendar**. Tick both calendar boxes on Google's page.

Use the built app on port 8000 for this, not the Vite page. While the consent screen is in testing, Google ends the connection after 7 days, and you connect again. Once it is published, it lasts.

## Test it

```bash
cd backend && uv run pytest          # free: Sarvam is replaced by a stand-in
cd ../frontend && npm test
```

Every pull request runs both, with a real Postgres, builds the image and looks for leaked keys (`.github/workflows/checks.yml`). `backend/tests/privacy` tries every address in the app as somebody else. **A new address fails it until you add it to one of the lists there.**

The database tests are skipped unless you point them at a [test database](docs/voice-guest.md#run-it).

## Stack

| Part | Choice |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | FastAPI, Python 3.12 |
| Database | Postgres: Docker on your computer, Supabase when deployed |
| Files and login | Supabase |
| AI | Sarvam: `sarvam-105b`, `saaras:v4`, `mayura:v1`, `bulbul:v4-flash` |
| Tools for other AI apps | MCP Python SDK, built but not switched on in the app |

## Structure

```
backend/
  app/
    main.py           the whole app
    core/             settings, and who is signed in
    agent/            turns a sentence into a request, and works out times
    calendar/         connecting Google Calendar, reading it and booking calls
    voice/            speech, translation, files, the spending limit, and
                      install_voice(), which adds every route to an app
    features/
      auth/           your account and how your agent behaves
      circle/         the people you added, how often you'd like to talk, and linking
      home/           what is around the chat on the home screen
      chat/           the chat, and what appears in it
      moments/        one request to talk, shared by both people
      reminders/      what people asked to be reminded of
      thoughts/       voice notes, photos and written lines
      guest/          links that open without an account
    demo/             the made-up people at /demo, apart from every real account
    mcp/              tools for other AI apps, not switched on yet
    db/               runs the database files
  db/migrations/      numbered SQL, including who may read each row
  tests/
frontend/
  index.html          the app: sign in, set up your agent, chat
  chat.html           the chat without login, for app.voice.dev
  record.html         record a thought without the chat
  guest.html          the page someone opens from WhatsApp
  src/
    features/         the screens: sign-in and setup, chat, thoughts, guest
    voice/            recorder, player and words in each language
    styles/           colours, type and shared parts of the design
docs/
  voice-guest.md      how it works, and how to plug in your part
  deploy.md           putting it on a public address
Dockerfile, fly.toml  the image, and the host it runs on
```

Folders that hold only a `.gitkeep` are waiting for their feature.

## Layer rules

1. `api` checks input and calls `service`.
2. `service` holds the rules and is the only file that saves data.
3. The chat agent and the MCP tools call `service`, so a button and an agent follow the same rules.
4. The AI never touches data. It only fills in a form.
5. Features use each other only through functions the team has agreed to share, never each other's tables or files.

## Working rules

- One branch per piece of work, named by feature, like `f2-push-nudge`.
- Small pull requests, one reviewer, merged the same day.
- Edit only the folders you own. Tell the group before changing a shared piece.
- Number database files from your own range, and never edit one that someone has already run.
- No passwords or keys in chat or in the repo. Copy `.env.example` to `.env`.

## A feature is done when

- It works on a phone at the deployed link.
- Its tests pass, including who must *not* see the data.
- Failure shows a clear message.
- One teammate has reviewed it.
