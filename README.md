# TechThat — Apps Directory (first draft)

A Google Play-style catalog of vibe-coded apps. It displays app details and links out to the App Store, Google Play, or the app's own website (no binary hosting). Users submit apps and categories through simple admin forms.

## Tech stack
- **Frontend:** Next.js 15 (App Router) + React 19 + TypeScript, Tailwind CSS v4, next-intl (en/he + RTL), React Hook Form + Zod
- **Backend:** Python FastAPI + Beanie (Motor) ODM + Pydantic v2
- **Database:** MongoDB (local via docker-compose, or any `MONGO_URI`)

## Layout
```
backend/    FastAPI app (app/) + seed script (scripts/)
frontend/   Next.js app (src/), messages/ for i18n
planning/   MongoDB collection JSON schemas (source of truth)
```

## Prerequisites
- Node.js 20+
- Python 3.11+
- Docker (for the local MongoDB) **or** an existing `MONGO_URI`

## 1. Environment
The backend reads a `.env` at the **repo root** (a `backend/.env` overrides it). Copy `backend/.env.example` to `.env` and set at least:
```
JWT_SECRET=<long random value>
MONGO_URI=mongodb://localhost:27017
MONGO_DB_NAME=vibedir
```
Optional groups in the same file: `GOOGLE_*` (Google sign-in), `SMTP_*` (email), `SEED_*` (sample users), `CLOUDINARY_*` (image uploads).

The frontend reads `frontend/.env.local`. Copy `frontend/.env.example` to it; `API_BASE_URL` defaults to `http://localhost:8000`.

## 2. Database
```powershell
docker compose up -d   # MongoDB on localhost:27017
```
(Skip if your `MONGO_URI` points at an external/hosted MongoDB.)

## 3. Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m scripts.seed     # sample categories/apps (idempotent)
.\.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```
- API docs: http://localhost:8000/docs
- Endpoints: `GET/POST /api/categories`, `GET /api/apps?category=&q=&platform=&locale=`, `GET /api/apps/{slug}?locale=`, `POST /api/apps` (sign-in required), `GET /api/apps/mine`, `GET/PATCH /api/apps/mine/{slug}` (owner only, sign-in required)
- Auth: `/api/auth/*` (register, login, logout, refresh, me, verify-email, forgot/reset password, change-password, Google), `PATCH /api/users/me`

## 4. Frontend
```powershell
cd frontend
npm install
npm run dev
```
- App: http://localhost:3000 → redirects to `/en` or `/he`
- Sign in: http://localhost:3000/en/login · Register: `/en/register` · Account: `/en/account`
- Admin (not linked from public nav): http://localhost:3000/en/admin

## 5. Google sign-in (optional)
1. In Google Cloud console, create an OAuth client ID of type **Web application**.
2. Authorized JavaScript origins: `http://localhost:3000`
3. Authorized redirect URIs: `http://localhost:3000/api/auth/google/callback`
4. Put the client ID and secret in the root `.env` as `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET`. `GOOGLE_REDIRECT_URI` must match step 3.

## 6. Local email (Mailpit)
- Mailpit starts with `docker compose up -d`. Web UI: http://localhost:8025 · SMTP: `localhost:1025`.
- Set `SMTP_HOST=localhost` and `SMTP_PORT=1025` in the root `.env`.
- If `SMTP_HOST` is empty, emails are logged to the backend console instead.

## 7. First admin
- Either add the email to `ADMIN_EMAILS` in the root `.env` (applied when that email registers or first signs in with Google), or run `.\.venv\Scripts\python -m scripts.make_admin you@example.com` from `backend/` for an existing user.
- `SEED_ADMIN_EMAIL` and `SEED_ADMIN_PASSWORD` create a verified admin when the seed script runs.

## 8. Tests
- Backend (needs MongoDB running; tests use the `vibedir_test` database): `cd backend` then `.\.venv\Scripts\python -m pytest tests -q`
- Frontend: `cd frontend` then `npx.cmd tsc --noEmit` and `npx.cmd next build`. Unit tests are not set up yet.

## Notes / scope
- Locales `en` (default) + `he` (RTL); content fields stored as `{ en, he }` with English fallback.
- `/admin` requires an admin account. The backend `require_admin` dependency is the real security boundary.
- Image uploads go through Cloudinary (`CLOUDINARY_*`) and require sign-in.
- Indexes (unique slug, status+category, status+featured) are created automatically on backend start.

## Follow-ups
- The access token stays valid up to 15 minutes after logout (no per-request session check).
- `require_verified_email` exists but is not yet applied to `POST /api/apps`.
- Playwright end-to-end tests are not set up (new dependency, needs approval).
- Frontend unit tests (Vitest, Zod schemas, `isSafeNextPath`) are not written.
- `cryptography` is pulled in by Authlib but is not pinned in `requirements.txt`.
- Auth-related Hebrew strings were drafted without native review.
- Every non-GET request must send `X-Requested-With` (the frontend client does this).

## Next steps
Moderation workflow · link-health checks · Atlas Search · reviews & analytics
