# Sprint 4 — Credits, payments and revenue controls

## Included foundation
- Server-side M-Pesa Daraja STK Push integration (sandbox/production base URL selected by environment).
- Supabase service-role REST access is server-only; browser receives only its own balance and order history.
- Wallet balance and append-only credit ledger.
- Atomic credit reservation/refund RPCs for generation requests.
- M-Pesa callback settlement is idempotent by CheckoutRequestID, receipt and ledger reference.
- Fixed server-owned packages; clients cannot submit a price or credit quantity.

## Supabase migration
Run `supabase/sprint4.sql` after `sprint3.sql`. Do not expose the service-role key or Daraja credentials in Vite variables.

## Required backend environment
`SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`,
`DARAJA_ENV=sandbox` (or `production`),
`DARAJA_CONSUMER_KEY`, `DARAJA_CONSUMER_SECRET`,
`DARAJA_SHORTCODE`, `DARAJA_PASSKEY`,
`DARAJA_CALLBACK_URL` (public HTTPS callback URL),
`DARAJA_TRANSACTION_TYPE=CustomerPayBillOnline`.

## Fixed packages (KES)
- starter: KES 100 → 10 credits
- creator: KES 250 → 30 credits
- studio: KES 500 → 70 credits

These are initial product defaults, not a market-validated price list. Change them only in the trusted backend configuration.

## Payment lifecycle
1. Authenticated user requests a package and Kenyan mobile number.
2. Backend creates a pending order using the fixed package price, then initiates STK Push.
3. Daraja calls the public callback. Only a successful Daraja result with a receipt grants credits.
4. Duplicate callbacks cannot grant credits twice. Failed/cancelled callbacks never grant credits.
5. Reconcile pending orders using Daraja STK Push Query before treating a missing callback as failure.

## Launch blockers
- Register an HTTPS callback URL in Daraja and complete sandbox tests with Safaricom test credentials.
- Configure Supabase project secrets and run migrations.
- Implement and verify credit reservation/refund around both generation endpoints before enabling paid generation in production.
- Add admin-only reporting with an explicit admin role; do not infer admin from email address.
- Add rate limits, payment reconciliation, privacy/consumer terms, support/refund policy and production monitoring.

Never mark an order paid from the synchronous STK Push acknowledgement. It is only an acknowledgement that the prompt was accepted; the asynchronous callback is the payment result.
