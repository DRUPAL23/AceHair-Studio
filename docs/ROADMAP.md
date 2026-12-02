# Roadmap

| Sprint | Scope | Status |
|---|---|---|
| 0 | Product definition and architecture | Complete |
| 1 | Responsive studio MVP and demo mode | Complete |
| 2 | Six-style AI generation and preview gallery | Complete |
| 3 | Supabase authentication and private saved looks | Implemented; external setup required |
| 4A | Wallet schema, immutable credit ledger, M-Pesa STK Push, callback settlement and checkout UI | Implemented; sandbox verification required |
| 4B | Credit enforcement on single/batch generation, refund/reconciliation, admin revenue analytics and abuse controls | Pending |
| 5 | Production hardening, monitoring, security review and launch | Pending |

Sprint 4A is a payment foundation, not a production-ready paid-generation release. Never grant credits from the synchronous STK acknowledgement; only a verified successful callback may settle an order. Do not enable public paid usage until Sprint 4B and sandbox/production readiness checks pass.
