# NyayMitra — instructions for Claude Code

AI legal-information platform for Indian citizens: case tracking (eCourts NJDG),
an AI advisor grounded in the user's case (Gemini), IndianKanoon precedents,
plain-language summaries of uploaded legal documents, and hearing reminders.

`CONTEXT.md` is the original product brief. Where it disagrees with this file
(SDK, model names, branch), this file wins.

## Non-negotiables

- Every AI answer shown to a user ends with exactly:
  "This is legal information, not legal advice. Please consult a licensed advocate for your specific situation."
  Enforce it in code (append if the model omitted it), not only in the prompt.
- Never commit secrets: `.env`, `.env.local`, Firebase service-account JSON, API keys.
  Only `.env.example` (placeholders) is committed.
- Default branch for real work is `master`. `main` is a stale, unrelated history;
  do not touch it without the owner's explicit approval.
- One fix or feature per PR, against `master`. The owner reviews and merges each one.
  Commit prefixes: `feat:`, `fix:`, `chore:`, `refactor:`, `test:`, `docs:`.

## Stack (current)

- Backend: FastAPI, Python 3.12 (3.11 works locally; Vercel runs 3.12+), Pydantic v2, httpx, firebase-admin.
- AI: **`google-genai` SDK** (`from google import genai`). The old
  `google-generativeai` package is deprecated; do not add it back.
  Model ids come from config (`GEMINI_MODEL`, `GEMINI_MODEL_PRO`), never hard-coded
  in routers. Check https://ai.google.dev/gemini-api/docs/models before changing a default.
- Frontend: Next.js 14 App Router, TypeScript strict, Tailwind, lucide-react,
  Firebase client SDK (auth).
- Data: Firestore (profiles, cases, chats, alerts), Firebase Auth, Firebase Storage.

## Layout and run commands

Backend imports are package-absolute (`from backend.core.config import config`),
so run everything **from the repo root**:

```bash
# backend
python -m venv backend/venv && backend/venv/bin/pip install -r backend/requirements.txt
uvicorn backend.main:app --reload            # http://localhost:8000/docs
pytest backend/tests -q

# frontend
cd frontend && npm ci
npx tsc --noEmit && npm run build
npm run dev                                   # http://localhost:3000
```

The owner works on Windows / PowerShell. When giving the owner commands, give the
PowerShell form (`backend\venv\Scripts\Activate.ps1`, `$env:VAR="..."`).

## Backend conventions

- Routers (`backend/routers/`) only parse requests, call a service, and shape the response.
  Business logic lives in `backend/services/`.
- Request/response shapes are Pydantic models in `backend/models/`.
- Env vars are read only in `backend/core/config.py`; elsewhere import `config`.
- All Gemini calls live in `backend/services/ai/gemini.py`.
- All routes are `async`. Use `httpx.AsyncClient` for outbound HTTP.
- Firestore: `doc.exists` is a property, not a method.
- Streaming endpoints return `text/plain` chunks; the frontend must read them
  with a stream reader, not `response.json()`.
- JSON field names over the wire are **snake_case** (`conversation_history`,
  `case_id`). Frontend types mirror that.
- External APIs (eCourts, IndianKanoon, Gemini) must have a mock/fallback path so
  the app and tests run without keys.

## Frontend conventions

- Server components by default; `"use client"` only when state or browser APIs are needed.
- Import alias `@/*` → `src/*`. Components PascalCase, hooks `useX.ts`, utils camelCase.
- All backend calls go through `src/lib/api/`; types live in `src/lib/types/`. No `any`.
- Brand: navy `#1A2744`, saffron `#E07B39`, white, light navy `#EEF1F8`, muted `#6B7A9A`.

## Definition of done for a PR

1. Tests added or updated for the change (pytest for backend).
2. `pytest backend/tests -q` passes; `npx tsc --noEmit` and `npm run build` pass in `frontend/`.
3. CI is green.
4. PR description says what changed, how it was verified, and anything the owner
   must do by hand (keys, console settings).
