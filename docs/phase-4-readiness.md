# Phase 4 readiness

## Verified locally

- [x] Existing UI, mock persistence and regression tests remain available.
- [x] Supabase SSR browser/server integration, API user verification and strict mode selection implemented.
- [x] Three SQL migrations, relational seed, organization scoping and role tests exercised in a disposable PostgreSQL engine.
- [x] Approval is simulated. The database contains no delivery transport, mail secrets or answer keys.

## Pending before introducing live data or providers

- [ ] Identify the exact development project, verify existing state, apply reviewed migrations and check advisors.
- [ ] Configure restricted runtime credentials, verified TLS, Auth redirects and a test-only mail sink.
- [ ] Import twice, compare counts and verify all three roles using actual Supabase-issued sessions across two synthetic organizations.
- [ ] Validate revocation, recovery, production-like concurrent updates, audit retention, backup restore and incident response.
- [ ] Review the synthetic knowledge baseline and adjudicate evaluation labels. Restrict offline answer access.
- [ ] Obtain explicit authorization before any model, mailbox, scheduled sending, paid resource or deployment work. No Phase 4 activity has started.
