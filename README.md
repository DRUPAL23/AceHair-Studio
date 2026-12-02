# AceHair Studio AI

A mobile-first virtual barber studio for previewing personalized hairstyles on a user's own portrait.

## Status
Sprint 0 and Sprint 1 are committed. Sprint 2 adds six-style batch generation through the server-side image-edit API. The app supports local demo mode without credentials and a server-side OpenAI image-editing adapter when configured.

## Quick start

Requirements: Node.js 20+, Python 3.11+.

```bash
# backend
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The frontend proxies `/api` to the backend.

## Sprint 2: six-look generation

POST /api/generate-batch creates six distinct styles from one uploaded portrait: low taper, mid fade, rounded afro, modern flat top, two-strand twists and short locs. Two provider requests run concurrently; failures are reported per style. Batch generation can make six billable image requests. Configure quotas and usage controls before public launch.

## AI provider
Set `OPENAI_API_KEY` in the backend environment. Never put provider keys in frontend code. Without a key, the app stays in clearly labelled demo mode. See `.env.example`.

## Privacy
Images are processed in memory by the API; this MVP does not persist uploaded or generated images. Do not upload images without the subject's permission. Add authentication, rate limiting, retention controls and a privacy notice before public production use.

## Docker
`docker compose up --build` starts the frontend and API. Configure the API key in the backend environment if real generation is required.

## Sprint 3 — Accounts and saved looks
Set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY in frontend build environment. Run supabase/sprint3.sql in Supabase SQL Editor and enable email/password authentication. Signed-in users can save generated images in a private Storage bucket, list saved looks and delete them. RLS and Storage policies scope records/files to the authenticated user. Never expose the service-role key in frontend code.


## Sprint 4 — Credits and M-Pesa billing foundation
Run `supabase/sprint4.sql` after Sprint 3. Configure the server-only variables in `backend/.env.billing.example` (never expose the Supabase service-role key or Daraja secrets in Vite). The backend exposes `GET /api/billing/packages`, `GET /api/billing/me`, `POST /api/billing/mpesa/stk-push`, and the public Daraja callback `POST /api/billing/mpesa/callback`. The UI includes KES credit packages and M-Pesa checkout. Credits are granted only after a successful callback and are deduplicated by checkout request/ledger reference.

**Important:** generation credit enforcement, six-credit batch reservation/refunds, automated reconciliation, admin revenue reporting and production sandbox verification are not yet complete. Do not launch paid generation or advertise metered access until those controls are implemented and tested. Initial package prices are configurable defaults, not validated pricing research.
