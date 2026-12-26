# Agara (AI Atlas)

An app that helps you actually talk to the people you care about.

You tell your agent who you want to talk to, typed or spoken. It finds a time with them, and you both just turn up for the call.

> **You:** "Riya se is hafte baat karni hai."
>
> **Agara:** shows what it understood, and asks before sending anything.
>
> **Riya:** gets your voice note and up to three times to choose from, and taps one.

Not everyone needs the app:

| They have | What happens |
|---|---|
| Agara | The question arrives in their own chat |
| Only WhatsApp | You send them a link. They hear your voice, read and hear it in their own language, and tap a time. No account needed |
| Neither | You get a good time to call them, and a Call button |

## What works today

It runs on a computer with two demo accounts. It has not been tried on a real phone. Google login works with a real Supabase project.

| Part | State |
|---|---|
| Chat that understands a typed or spoken request, in English and Hindi | Works |
| Voice notes, written down, translated and read aloud in 11 languages | Works |
| Web page for someone with no app: listen, answer, pick a time, call back. It asks before recording, and they can delete their answer | Works, in English and Hindi |
| Data kept in Postgres | Works locally, not tried on Supabase |
| Moving or cancelling a call by saying so, such as "I'm busy then" | Works |
| Remembering what you say about people, such as "Riya prefers evenings", and picking times that fit it. Private to you, and one tap forgets it | Works, in English and Hindi |
| Reminders: ask your agent in the chat, and it reminds you there, once or every day, week, month or year. Birthdays too | Works. No phone notifications yet |
| A call every week, such as "Dadi every Sunday at 6". The other person says yes each time | Works |
| Google Calendar: ask what you have planned, only offer times you are free, and make Meet links | Works between two real accounts. An agreed call goes into both calendars |
| Who to call next: one suggestion a day in the chat, in your free time and outside your quiet hours, and "Did you two talk?" after a call | Works between the demo accounts. Picks from your whole circle until people have their own rhythm |
| Google login, and setting up your own agent: its name, your language and quiet hours | Works |
| Home screen: your people, your next call and your reminders around the chat | Works. Books, films and memories have a design, and stay hidden until there is something to show |
| A public address | Ready to deploy, see [docs/deploy.md](docs/deploy.md). Not deployed yet |
| Adding your own people, and linking two accounts | Not started |
| Both agents looking in both calendars until a time suits, and agreeing alone once you allow it | Works between the demo accounts, not tried with two real calendars |
| The board: what you're watching, reading and making | Later |

## Run it

You need [uv](https://docs.astral.sh/uv/) and Node 22.12 or newer. To understand and translate what people say, it also needs a [Sarvam](https://www.sarvam.ai/) API key.

```bash
cp .env.example .env                 # then add your SARVAM_API_KEY
cd frontend && npm install && npm run build
cd ../backend && uv sync
uv run uvicorn app.main:app
```

Open <http://localhost:8000> in two tabs. Choose Om in one and Riya in the other, set up both agents, and ask Riya for a time.

- **Without a key** it still runs. Voices play, but nothing is understood or translated, so you tap a name instead.
- **Without a database** everything is forgotten when the server stops. [Keep it in Postgres](docs/voice-guest.md#keep-thoughts-after-a-restart) with Docker.
- **On Windows with a database**, add `--loop asyncio:SelectorEventLoop` to the `uvicorn` command. Postgres needs that event loop, and Windows doesn't use it by default.
- **Sarvam costs money.** All calls stop at ₹50 a day, and at ₹15 for one person. Change `SARVAM_DAILY_RUPEES` and `SARVAM_DAILY_RUPEES_EACH` in `.env`.
- **For a chat that is already under way**, set `DEMO_DATA=true`.

**This demo can't run on a public address.** Anyone could open it as Om or Riya, so the app refuses to start when `PUBLIC_URL` is one. It only runs with `APP_ENV=development` and an empty `SUPABASE_URL`.

### Use Google login instead

1. Make a [Supabase](https://supabase.com/) project.
2. In Google Cloud, make an OAuth client of type "Web application". Its redirect address is `https://<your project>.supabase.co/auth/v1/callback`. While the consent screen is in testing, add each person as a test user.
3. In Supabase, under Authentication, turn on the Google provider with that client's ID and secret. Under URL Configuration, allow `http://localhost:8000/`, and later the public address.
4. Under JWT Keys, check that the project signs with an asymmetric key (ES256 or RS256). The older shared secret is refused.
5. Fill in `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SERVICE_KEY` and `DATABASE_URL` in `.env`, then run `uv run python -m app.db.migrate` in `backend`.

A new account has nobody in it yet, because adding people is not built.

### Connect Google Calendar

1. In the same Google Cloud project, turn on the **Google Calendar API**.
2. In the OAuth client from above, add a second redirect address: `http://localhost:8000/v1/calendar/callback`. For a public address, add that one too, with your own `PUBLIC_URL` in front.
3. Put the client's ID and secret in `.env` as `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`, and restart.
4. Open Settings in the app and press **Connect Google Calendar**. Tick both calendar boxes on Google's page.

Use the built app on port 8000 for this, not the Vite page. While the consent screen is in testing, Google ends the connection after 7 days, and you connect again.

## Test it

```bash
cd backend && uv run pytest          # free: Sarvam is replaced by a stand-in
cd ../frontend && npm test
```

Every pull request runs both, with a real Postgres, builds the image and looks for leaked keys (`.github/workflows/checks.yml`). `backend/tests/privacy` tries every address in the app as somebody else. **A new address fails it until you add it to one of the lists there.**

The database tests are skipped unless Docker is running a [test database](docs/voice-guest.md#run-it).

## Stack

| Part | Choice |
|---|---|
| Frontend | React, TypeScript, Vite |
| Backend | FastAPI, Python 3.12 |
| Database | Postgres: Docker on your computer, Supabase when deployed |
| Files and login | Supabase |
| AI | Sarvam: `sarvam-105b`, `saaras:v4`, `mayura:v1`, `bulbul:v4-flash` |
| Agent tools | MCP Python SDK |

The AI only fills in a form. Code checks it, works out the times, and sends nothing before you say yes.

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
      home/           what is around the chat on the home screen
      chat/           the chat, and what appears in it
      moments/        one request to talk, shared by both people
      reminders/      what people asked to be reminded of
      thoughts/       voice notes, photos and written lines
      guest/          links that open without an account
    mcp/              lets other AI apps send a thought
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
3. Agent `tools` call `service`, so a button and the agent follow the same rules.
4. The agent reaches data only through tools.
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
