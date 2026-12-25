# Phase 5 verification

Local only. No API key, hosted database connection or verified Supabase project was available. No remote migrations, paid requests, email sends or deployments occurred.

| Check | Observed result |
|---|---|
| python -m pytest services/test_rag.py services/test_ai.py services/test_mock.py services/test_identity.py -q | 41 passed |
| node apps/web/tests/postgres.mjs | All five migrations applied to PGlite 0.6.4, PostgreSQL 19.0 and pgvector 1.0.0 |
| python services/check_database.py | Passed 21 RLS table check, separate organizations, manager/employee permissions, PG cosine and full-text queries, draft workflows and history |
| npm run lint and npm run build in apps/web | Passed ESLint, compilation and TypeScript |
| Playwright in apps/web | 10 passed including navigation at 1440, 820 and 390 pixels, playground, approval, draft preservation and version history |
| python services/evaluate_rag.py | 60 questions per method, 180 local rankings |
| python services/smoke_rag.py without opt-in | Stopped before authentication or provider calls |

Use the Validation archive only in a separate test workspace. Start the disposable database before database tests and a Next server on 127.0.0.1:3000 for Playwright. The browser suite launches an isolated mock API. No original evaluation answers are needed. The SDK tests use intercepted transports for vector batches and structured reference checks. Tests cover malformed PDFs, a synthetic DOCX XML fixture, text, JSON, Markdown, stale and invented references, index compatibility and expiration. Real PDF layout fidelity and hosted performance remain unverified.

[Comparison](rag-evaluation.md) · [Next phase gates](phase-6-readiness.md).
