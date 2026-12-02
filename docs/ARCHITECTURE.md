# Architecture and Sprint 0

## Product
AceHair Studio AI is a responsive virtual barber studio. Users upload a portrait, select a hairstyle, tune haircut parameters and request an image edit. The app aims to preserve identity and natural hair texture, but image models cannot guarantee perfect identity preservation.

## Components
- React, TypeScript and Vite frontend.
- FastAPI backend validates uploads and calls the image provider server-side.
- OpenAI image edits API adapter; provider key remains server-side.
- No database or persistent image storage in MVP. Supabase/PostgreSQL can be introduced for opt-in accounts, saved presets and generation history later.
- Docker Compose for local container deployment; GitHub Actions for build validation.

## Request flow
Browser file input -> multipart /api/generate -> MIME, size and dimension validation -> provider request -> base64 image response -> browser preview. Images are held in request memory and returned to the browser; this MVP does not write them to disk.

## Security and privacy
- Never expose OPENAI_API_KEY to Vite or client-side code.
- Restrict accepted image formats and upload size.
- Configure CORS explicitly.
- No image persistence, analytics or account tracking in MVP.
- Production hardening still required: authentication, per-user rate limits, abuse controls, retention/deletion policy, privacy notice and provider data-processing review.
- Ask users to upload only images they own or have permission to process.

## Decisions
- React/Vite and FastAPI provide a lightweight deployable MVP.
- Provider adapter boundary permits alternate image models later.
- Demo mode is explicit; without a key, generation returns a clear provider-not-configured response and does not fabricate an image.

## Sprint 0 acceptance
Architecture, request flow, security boundaries, deployment model and roadmap documented.
