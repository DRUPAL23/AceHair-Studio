# Roadmap

| Sprint | Scope | Acceptance |
|---|---|---|
| 0 | Product definition, architecture, privacy/security decisions | Architecture documented |
| 1 | Responsive studio UI, upload validation, catalogue, customization, API and demo mode | Frontend builds; backend compiles |
| 2 | Six-style generation, result gallery, downloads and partial-failure handling | Provider returns up to six genuine previews |
| 3 | Accounts, opt-in saved looks, Supabase schema and retention controls | Users manage their own saved looks |
| 4 | Usage limits, billing, analytics and admin controls | Metered plans and abuse controls tested |
| 5 | Production deployment, monitoring, security review and launch | Operational readiness verified |

Sprint 2 sends at most two provider requests concurrently. Each style returns an image or a per-style error. Six-look generation can incur up to six image charges. Add authentication, rate limits and quotas before public launch. Identity-preserving prompts are guidance, not a guarantee.
