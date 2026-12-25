# Deployment architecture
~~~mermaid
flowchart LR
 Browser -->|HTTPS same origin| Web[Vercel Next.js]
 Web -->|Server proxy secret| API[Cloud Run FastAPI]
 API -->|Public demo| Temp[Per-session SQLite in ephemeral storage]
 API -->|Separate authenticated environment| PG[Supabase PostgreSQL + pgvector]
 Web -->|Authenticated environments| Auth[Supabase Auth]
 API -->|Verify identity| Auth
 API --> Simulation[Local AI and simulated delivery]
 API --> Logs[Structured stderr]
 CI[GitHub Actions] -->|Manual review| Release[Protected environment]
~~~
No cross-origin browser API. The demo uses one process, one instance, one immutable image version and no traffic splitting. Scale-to-zero, restart or deployment invalidates sessions. Supabase is the separate authenticated target. Demo data never enters that target. No shared caching or live API fallback. Routes and failure behavior are in phase-10-contract.md.
