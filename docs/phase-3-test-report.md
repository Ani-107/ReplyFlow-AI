# Phase 3 test report

Local run on Windows. No hosted database, real credentials, paid resources, external mail or production changes were involved.

| Check | Observed result |
|---|---|
| Next.js production compilation, TypeScript and ESLint | Passed |
| pytest | 19 passed, covering existing mock workflows, dataset checks and four provider-response scenarios |
| Playwright regression | 8 passed, including review, reload, search, paging, version history and navigation at 390, 820 and 1440 pixels |
| Fresh embedded PostgreSQL | All three migrations applied in order. 17 public tables had RLS enabled |
| Seed twice | BrightNest retained 500 primary messages, 140 earlier messages, 500 customer and thread records each, 500 classifications, 500 extraction rows and 16 approved documents and versions |
| Database role and API scenario | Passed with a second organization of two threads, an outsider, employees, manager and admin. Verified assignment restrictions, cross-tenant denials, anonymous denial, audit mutation denial, no self-promotion, profile creation, membership grant and disable, reminder cancellation, stale revision rejection and sensitive approval denial at SQL level |
| PostgreSQL workflow | Routine approval, manager acknowledgment, rejection, escalation, knowledge append and stale write, stored aggregate checks, settings, reassignment and audit inserts passed |
| Supabase SDK browser scenario | Protected redirect, unauthenticated API rejection, registration and recovery requests, login, reload, aggregate count comparison for 30 days, logout and redirect passed against a loopback Auth protocol fixture |
| Hosted Supabase | Pending. No selected project or hosted migration, import, identity or policy verification |

## Reproduce

Install dependencies and build as described in [setup](supabase-setup.md). For the full suite extract the validation bundle into the same project directory as the app. With the local preview running in mock mode and the Python virtual environment active, run:

~~~powershell
python -m pytest services -q
Set-Location apps/web
npm.cmd test
node_modules\.bin\tsc.cmd --noEmit
node_modules\.bin\eslint.cmd app components lib proxy.ts
~~~

From the project root in a new terminal start the disposable, loopback-only PostgreSQL engine with `node apps/web/tests/postgres.mjs`. Wait for all three migrations and the listening message. Do not leave this test socket running after tests. In a second terminal with the Python environment active:

~~~powershell
python services/check_database.py
Set-Location apps/web
node tests/session.mjs
~~~

Stop the PostgreSQL fixture with Ctrl+C. It stores data in memory. The browser harness starts temporary servers on 3011 and 8136, then stops them. The normal Playwright suite uses 8127. The SQL runner inserts only into the disposable engine on port 55487. Reserve that port for the fixture.

## Limits and remaining acceptance

PGlite executes PostgreSQL SQL and RLS locally. It does not reproduce hosted auth.users administration, PostgREST, a production connection pool, or concurrent multi-process traffic. Test setup uses a privileged connection to bootstrap synthetic Auth IDs, then SET LOCAL ROLE authenticated and transaction-local subject claims for RLS assertions. Application transactions use replyflow_runtime. The browser test runs the actual SDK with a synthetic provider response. No hosted tokens were used. Test inputs include no real passwords.

Before remote acceptance, use a dedicated project with confirmed synthetic accounts in two organizations. Verify logins for all three roles, real session expiry and recovery through a mail sandbox, PostgREST user-scoped reads, transaction pooling, role grants and RLS advisors. Repeat simultaneous claims and stale approvals on native PostgreSQL. Exercise rollback on a failed audit write and review log retention. No security certification or production readiness is claimed.
