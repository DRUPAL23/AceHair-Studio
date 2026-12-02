# Roadmap

| Sprint | Scope | Acceptance |
|---|---|---|
| 0 | Product definition, architecture, privacy/security decisions | Architecture and risk boundaries documented |
| 1 | Responsive studio UI, upload validation, catalogue, customization, barber notes, API and demo mode | Local app runs; frontend builds; backend compiles |
| 2 | Configure image provider, real portrait transformation, quality and failure testing | Configured API key yields edited image; errors handled |
| 3 | User accounts, opt-in saved looks, Supabase schema and retention controls | Authenticated user can manage own saved looks |
| 4 | Usage limits, billing, analytics and admin controls | Metered plans and abuse controls tested |
| 5 | Production deployment, monitoring, security review and launch | Deployment health checks and operational runbook |

## Immediate setup
1. Install Node.js 20+ and Python 3.11+.
2. Install frontend dependencies in frontend.
3. Install backend requirements in backend.
4. Set the provider key only in the backend environment.
5. Run FastAPI on port 8000 and Vite on port 5173.
