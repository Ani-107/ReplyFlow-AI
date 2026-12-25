# Phase 6 verification

Combined local run: 107 passed in 52.01 seconds across review, engagement, Phase 4 AI, mock workspace, identity and retrieval suites. The two new suites contributed 33 review cases and 33 engagement cases. Full dataset tests were excluded to preserve the held-out split. Playwright passed 12 scenarios in 39.1 seconds. ESLint, Next.js production compilation and TypeScript passed.

The review suite exercised risk escalation, employee permission denial, manager acknowledgment, invalid pricing and promises, tampered evidence, invalidation on edit, reply, expiry and policy revision, stale concurrent approval, feedback privacy, restoration and inert ready status. An initial mismatch prioritized validation failure over invalidation. The corrected workflow retains both the invalidation state and current findings.

Seven migrations applied to isolated PostgreSQL 19.0 via PGlite with pgvector 1.0.0. The integration harness counted 33 RLS-protected public tables. Two synthetic organizations, runtime restrictions, manager-only sensitive decisions, assignment checks, audit mutation denial and simulated scheduler persistence passed. Provider authentication was replaced by controlled identities. No hosted auth or external mail test was performed.

Reproduce in an isolated validation overlay with python -m pytest services/test_reviews.py services/test_engagement.py services/test_ai.py services/test_mock.py services/test_identity.py services/test_rag.py -q. Start node apps/web/tests/postgres.mjs before python services/check_database.py. In apps/web run npm run lint, npm run build, npm start and npm test in separate terminals as appropriate. Roll back to the prior local application with the extra tables preserved. Never reset a shared target.

[Phase 7 checklist](future-gmail-integration.md)

The existing preview stored all 500 synthetic rows in the older snapshot format. Queue reads now normalize the legacy approval flag without rewriting those records. A dedicated regression covers this. Post-fix verification through the Next proxy returned 200 for the queue, detail, follow-up session and analytics. A separate Playwright check opened the Approval Queue, Escalation Center and Follow-Up Center on the preserved preview.
