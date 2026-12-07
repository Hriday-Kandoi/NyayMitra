# Deploying NyayMitra on Vercel

NyayMitra is two Vercel projects built from the same GitHub repo:

| Project | Root Directory | Framework preset | What it serves |
|---|---|---|---|
| `nyaymitra` (frontend) | `frontend` | Next.js | the website |
| `nyaymitra-api` (backend) | `./` (repo root) | FastAPI | the API (`backend/main.py`, via `pyproject.toml`) |

Deploy the **backend first**, because the frontend needs its URL.

## 1. Backend project

1. vercel.com → **Add New → Project** → import `NyayMitra`.
2. Project name: `nyaymitra-api`. Framework preset: **FastAPI**. Root Directory: leave as `./`.
3. Environment variables (Settings → Environment Variables):

   | Name | Value |
   |---|---|
   | `GEMINI_API_KEY` | your key from https://aistudio.google.com/apikey |
   | `FIREBASE_PROJECT_ID` | `nyaymitra-29825` |
   | `FIREBASE_CLIENT_EMAIL` | `client_email` from the service-account JSON |
   | `FIREBASE_PRIVATE_KEY` | `private_key` from the JSON, pasted as-is including `-----BEGIN PRIVATE KEY-----` |
   | `FIREBASE_STORAGE_BUCKET` | from Firebase console → Project settings (optional for now) |
   | `CORS_ORIGINS` | the frontend URL, e.g. `https://nyaymitra.vercel.app` (fill in after step 2, then redeploy) |
   | `CORS_ORIGIN_REGEX` | optional, for preview deploys: `https://nyaymitra-.*\.vercel\.app` |
   | `NODE_ENV` | `production` |
   | `CRON_SECRET` | any long random string (Vercel Cron sends it to `/alerts/run`) |
   | `RESEND_API_KEY` | optional: from https://resend.com, to actually email hearing reminders |
   | `REMINDER_FROM_EMAIL` | optional: e.g. `NyayMitra <reminders@yourdomain.com>` once your domain is verified in Resend |

4. Deploy. Check `https://<backend-url>/health` returns `{"status":"ok"}` and `/docs` shows the API.
5. Settings → Git → **Production Branch** = `master` (the GitHub default branch `main` is old code).

## 2. Frontend project

1. **Add New → Project** → import `NyayMitra` again.
2. Project name: `nyaymitra`. Framework preset: **Next.js**. Root Directory: `frontend`.
3. Environment variables: every `NEXT_PUBLIC_FIREBASE_*` value from `frontend/.env.local`, plus
   `NEXT_PUBLIC_API_URL` = the backend URL from step 1 (no trailing slash).
4. Deploy, then Settings → Git → **Production Branch** = `master`.
5. Put the frontend URL into the backend's `CORS_ORIGINS` and redeploy the backend.
6. Firebase console → Authentication → Settings → **Authorized domains** → add the frontend domain, or Google sign-in will fail.

## Limits to know

- Uploads are capped at 4 MB (Vercel's request body limit is 4.5 MB).
- Each API request can run up to 60 s (`vercel.json`); AI answers stream well within that.
- Chat, document summaries and judgment search need a signed-in user once Firebase is configured, and are rate limited per user.
- Never paste keys into the repo. They live only in Vercel's Environment Variables and your local `.env` files.

## 3. Lock down Firestore

Firebase console → Firestore Database → **Rules** → replace everything with the contents of
`firestore.rules` from the repo → **Publish**. Without this, Firestore may be left in
"test mode", where anyone can read and write every user's data.

## 4. Hearing reminders

`vercel.json` schedules `/alerts/run` daily at 03:30 UTC (9:00 AM IST). Vercel calls it with
`Authorization: Bearer $CRON_SECRET`. Without `RESEND_API_KEY` the job runs but only logs reminders.
Resend's test sender (`onboarding@resend.dev`) can only email your own Resend account address;
verify a domain in Resend to email real users.
