# Sprint 3 — Accounts and saved looks

- Supabase email/password sign-up and sign-in.
- Private per-user image storage and saved-look metadata.
- User-scoped gallery and delete action.
- Postgres RLS and Storage object policies.

## Setup
1. Create Supabase project and enable email/password authentication.
2. Run `supabase/sprint3.sql` in SQL Editor.
3. Set `VITE_SUPABASE_URL` and `VITE_SUPABASE_ANON_KEY` in frontend build environment.
4. Rebuild and deploy frontend.

Only the public anon key belongs in browser configuration. Never expose service-role credentials.
