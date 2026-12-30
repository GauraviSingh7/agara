# Putting Agara on a public address

One copy of the app on [Fly.io](https://fly.io) in Singapore (`sin`), next to a Supabase database in Singapore. Fly has no region in India any more: from 15 January 2027 it keeps six, and Singapore is one of them. `fly platform regions` shows what is open today.

The app never sleeps, because reminders and nudges run inside the app. Any host works that runs a Docker image, gives it `https`, and keeps one copy awake.

You need the accounts yourself. Nothing here creates them.

## 1. Supabase

1. Make a project in **Southeast Asia (Singapore), `ap-southeast-1`**. The region can't be changed later.
2. Turn on Google login as in the [README](../README.md#use-google-login-instead). Under URL Configuration, set the Site URL to your public address, and allow it as a redirect too.
3. Under **Connect**, copy the **Session pooler** address (port 5432). The Transaction pooler (6543) can't be used, as bringing the database up to date needs a connection of its own.

The database files also make the private storage bucket `thoughts`, for voice notes and photos.

## 2. Google

Add the public address to the OAuth client from the README:

- `https://<your project>.supabase.co/auth/v1/callback` for login
- `https://<your address>/v1/calendar/callback` for Google Calendar

### Publish the app, so anyone can sign in

While the app is in **Testing**, only the test users you list can sign in, and Google ends their calendar access after 7 days. A judge's account isn't on that list. So, in Google Cloud:

1. Open **Google Auth Platform**, then **Audience**.
2. Press **Publish app** and confirm. The status becomes **In production**.

What that means until Google verifies the app, which can take months:

- **Signing in** works for any Google account. It only asks for the name and email address.
- **Connecting Google Calendar** shows "Google hasn't verified this app", because calendar access is a sensitive permission. Press **Advanced**, then **Go to** the app. Tell judges this before they try it.
- **At most 100 people**, over the project's whole life, can connect their calendar. The count never resets, so don't use this project to try things out with made-up accounts.
- The 7-day limit only applies to test users while the app is in Testing.

## 3. Fly

Install [flyctl](https://fly.io/docs/flyctl/install/), then in the main folder:

```bash
fly auth login
fly apps create <a name nobody has>
```

Put that name in `fly.toml`, as `app` and in `PUBLIC_URL`. Then give it the secrets, which never go in a file here:

```bash
fly secrets set --stage \
  SARVAM_API_KEY=... \
  SUPABASE_URL=... SUPABASE_PUBLISHABLE_KEY=... SUPABASE_SERVICE_KEY=... \
  DATABASE_URL=... ENCRYPTION_KEY=... \
  GOOGLE_CLIENT_ID=... GOOGLE_CLIENT_SECRET=... \
  SARVAM_PLACES_AGENT=...
fly deploy --ha=false
```

- **`SARVAM_PLACES_AGENT`** turns on places to meet. [places.md](places.md) shows how to make it. Leave it out to offer none.
- **`ENCRYPTION_KEY`** encrypts what people ask their agent to remember. `.env.example` shows how to make one. Without it the agent remembers nothing. Keep a copy somewhere safe, as what was kept with a lost key can't be read again.
- `--ha=false` matters: Fly makes two copies otherwise, and each would run its own reminders.
- Before the new version takes over, Fly brings the database up to date. If that fails, the old one stays up.
- Every later deploy is `fly deploy`. The app is away for a few seconds, as the old copy stops first.

## 4. Check it

1. `https://<your address>/healthz` answers `{"status":"ok"}`.
2. The first screen offers **Continue with Google**, and no made-up people.
3. Sign in on two phones, and record a voice note on each. The microphone only works on `https`.
4. Open a WhatsApp link on a phone that is not signed in.
5. `fly status` shows one machine in `sin`, and it is still running after a night.
6. Sign in on a phone with a Google account that was never a test user.

Open `https://<your address>/demo` in a private window too. It opens as Aarav, with no sign-in.

Then add someone with **Add someone**, ask for a call, open the link in a private window and pick a time.

To have two accounts ask each other in the app, link them: on the first phone choose the person on Home, tap **Link with** under their name, then **Invite**, and send the link to the second phone. Answer it there, then say yes on the first phone. Until then, everyone you add gets a link for each request.

## What protects it

- **The demo login can't run there.** The app refuses to start when `PUBLIC_URL` is a public address and login is not set up. In the image, `APP_ENV` is `production` from the start.
- **`/demo` is something else, and is safe there.** With `PUBLIC_DEMO=true`, a second copy of the app runs at `/demo` with made-up people, no database and no Google keys. Each visitor gets people of their own, and nobody signs in as anyone real. It is kept in memory, so a restart or deploy ends every visit. All visitors together spend at most `SARVAM_DEMO_DAILY_RUPEES` a day, on top of `SARVAM_DAILY_RUPEES`. After that, people tap a name instead of being understood.
- **It refuses to start without `https`** in `PUBLIC_URL`, as links to WhatsApp are made with it.
- **The list of all addresses (`/docs`) is off** outside development.
- `.env` never gets into the image, and the app runs as a user who can't change its own files.
- **Spending** stops at `SARVAM_DAILY_RUPEES`, set in `fly.toml`.

`./scripts/check-image.sh agara` tries the first two on a built image, and so does every pull request.

## Sample content

While developing (`npm run dev`) the web pages show a few invented things, so the screens can be seen before
the real data exists: sample updates, notes, books, films and memories. No build shows them unless it is
told to, so a build that forgot cannot put anything made up about someone's family on a public address. The
Docker image says so as well (`VITE_SHOW_SAMPLES=false` in the `Dockerfile`). To see them in a build, or to
hide them while developing:

```bash
cd frontend && VITE_SHOW_SAMPLES=true npm run build     # a build with the samples
cd frontend && VITE_SHOW_SAMPLES=false npm run dev      # developing without them
```

Real things (your people, calls, reminders, nudges, the memories your agent keeps) are always shown.
