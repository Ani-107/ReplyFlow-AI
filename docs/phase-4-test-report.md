# Phase 4 verification

The running local preview returned HTTP 200, 500 synthetic inbox rows and a ready local-rules mock status. The OpenAI key was absent. No dedicated hosted Supabase target was configured.

| Local check | Result |
|---|---|
| python -m pytest services/test_ai.py services/test_mock.py services/test_identity.py -q | 27 passed |
| python services/check_database.py against isolated PGlite | Passed migration, RLS, membership, role, revision, approval, audit, history and provider-double checks |
| npm test in apps/web | 9 Playwright cases passed including editing, regeneration, unsaved changes and responsive layouts |
| node tests/session.mjs in apps/web | Passed simulated Auth sign-in, refresh persistence, PostgreSQL AI review and logout |
| TypeScript, ESLint and Next production build | Passed |
| python services/evaluate_dev.py | [20 mock regression cases](phase-4-evaluation.md) |

Use the validation overlay in a disposable checkout. The database and session tests require the isolated socket and fixture services described in [the local database report](phase-3-test-report.md). Keep both modes mock. The provider double verified refusal handling, limits on scope and explicit consent without making paid requests.

An early database smoke check processed M0006 locally in mock mode before confirming split membership. It was outside development. The check now uses verified development record M0014 and passed again. M0006 was never transmitted or scored. No held-out answers were loaded for evaluation. The older full dataset test suite was excluded.

No live model, hosted identity, hosted concurrency or production deployment was verified. The local socket serializes connections. See [remaining checks](phase-5-readiness.md).
