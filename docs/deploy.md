# Putting Agara on a public address

One copy of the app on [Fly.io](https://fly.io) in Mumbai, next to a Supabase database in Mumbai. It never sleeps, because reminders and nudges run inside the app. Any host works that runs a Docker image, gives it `https`, and keeps one copy awake.

You need the accounts yourself. Nothing here creates them.

## 1. Supabase

1. Make a project in **Mumbai (ap-south-1)**.
2. Turn on Google login as in the [README](../README.md#use-google-login-instead). Under URL Configuration, set the Site URL to your public address, and allow it as a redirect too.
3. Under **Connect**, copy the **Session pooler** address (port 5432). The Transaction pooler (6543) can't be used, as bringing the database up to date needs a connection of its own.

The database files also make the private storage bucket `thoughts`, for voice notes and photos.

## 2. Google

Add the public address to the OAuth client from the README:

- `https://<your project>.supabase.co/auth/v1/callback` for login
- `https://<your address>/v1/calendar/callback` for Google Calendar

While the consent screen is in testing, add everyone as a test user. Google then ends calendar access after 7 days, so do it close to the demo.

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
  GOOGLE_CLIENT_ID=... GOOGLE_CLIENT_SECRET=...
fly deploy --ha=false
```

- **`ENCRYPTION_KEY`** encrypts what people ask their agent to remember. `.env.example` shows how to make one. Without it the agent remembers nothing. Keep a copy somewhere safe, as what was kept with a lost key can't be read again.
- `--ha=false` matters: Fly makes two copies otherwise, and each would run its own reminders.
- Before the new version takes over, Fly brings the database up to date. If that fails, the old one stays up.
- Every later deploy is `fly deploy`. The app is away for a few seconds, as the old copy stops first.

## 4. Check it

1. `https://<your address>/healthz` answers `{"status":"ok"}`.
2. The first screen offers **Continue with Google**, and no made-up people.
3. Sign in on two phones, and record a voice note on each. The microphone only works on `https`.
4. Open a WhatsApp link on a phone that is not signed in.
5. `fly status` shows one machine, and it is still running after a night.

Two accounts can't ask each other for a time yet: adding people and linking accounts is not built.

## What protects it

- **The demo login can't run there.** The app refuses to start when `PUBLIC_URL` is a public address and login is not set up. In the image, `APP_ENV` is `production` from the start.
- **It refuses to start without `https`** in `PUBLIC_URL`, as links to WhatsApp are made with it.
- **The list of all addresses (`/docs`) is off** outside development.
- `.env` never gets into the image, and the app runs as a user who can't change its own files.
- **Spending** stops at `SARVAM_DAILY_RUPEES`, set in `fly.toml`.

`./scripts/check-image.sh agara` tries the first two on a built image, and so does every pull request.

## Sample content

On a computer the web pages show a few invented things, so the screens can be seen before the real data
exists: sample updates, other people's free times, notes, books, films and memories. The Docker image
turns them off (`VITE_SHOW_SAMPLES=false` in the `Dockerfile`), so a public address never shows anyone
something made up about their own family. To see the same on your own computer, build with it:

```bash
cd frontend && VITE_SHOW_SAMPLES=false npm run build
```

Real things (your people, calls, reminders, nudges, the memories your agent keeps) are always shown.
