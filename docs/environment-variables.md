# Configuration
Templates in config/ cover local, test, staging, demo and production. Put only server-side values in the service that needs them. No NEXT_PUBLIC secrets. Values are strings. Booleans use lowercase true or false.

| Location | Names and purpose |
|---|---|
| Both | APP_ENV selects local, test, demo, staging or production. Set APP_VERSION to the immutable release ID. REPLYFLOW_MODE is mock for a demo, supabase for hosted staff. FRONTEND_URL and BACKEND_URL are exact HTTPS origins with no path or trailing slash. PROXY_SECRET is a shared random secret of at least 32 characters, required for hosted requests. Rotate together. |
| Web only | INTERNAL_API_URL overrides BACKEND_URL for local testing. Leave blank when hosted. MAINTENANCE=true stops workspace traffic. |
| Authenticated deployments only | SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY for both. FastAPI alone gets DATABASE_URL for the restricted TLS login, PGSSLROOTCERT as a mounted file path and REPLYFLOW_ORG_ID as a UUID. Never use service role credentials. |
| Backend | DEMO_MODE=true for visitor isolation. PORT defaults to 8080 in Docker. OPERATOR_TOKEN is a distinct random secret of at least 32 characters or leave empty to deny system access. LOG_LEVEL=INFO records all requests. Other values record errors only. REQUEST_TIMEOUT_SECONDS=55. REPLYFLOW_DB is local-only storage. |
| Limits | DEMO_TTL_SECONDS=1800, DEMO_MAX_SESSIONS=24, DEMO_STARTS_PER_MINUTE=12, REQUESTS_PER_MINUTE=120 per visitor. AI limits are in cost-management.md. |
| Seeding process only | MIGRATION_DATABASE_URL, CONFIRM_DEV_ORG, REPLYFLOW_ORG_ID, PGSSLROOTCERT, SEED_ADMIN_ID and optional SEED_EMPLOYEE_ID and SEED_MANAGER_ID. |
| Locked | GMAIL_INTEGRATION_ENABLED, GMAIL_SEND_ENABLED, SEND_ENABLED, FOLLOW_UP_SCHEDULER_ENABLED and LIVE_AI_EVALUATION_ENABLED must be false. No Gmail credentials. Legacy switches are placeholders and do not activate integrations. |
| Retrieval | EMBEDDING_MODE=mock, EMBEDDING_DIMENSIONS=1536, OPENAI_EMBEDDING_MODEL=text-embedding-3-small is unused in mock. CHUNK_TARGET=500, CHUNK_OVERLAP=65, RAG_CANDIDATES=10, RAG_TOP_K=5, RAG_MINUTE_LIMIT=30. Reindex after changing representation. |

No permissive CORS. FRONTEND_URL is the single trusted origin. External auth and backend URLs must match the environment. An existing demo cannot be converted to staff mode by changing a browser flag.
