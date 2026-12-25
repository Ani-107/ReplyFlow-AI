# AI service architecture

~~~mermaid
flowchart LR
  UI[Review workspace] --> Proxy[Next.js allowlisted routes]
  Proxy --> API[FastAPI identity and membership]
  API --> Store[Authorized snapshot and request reservation]
  Store --> Gate{Mode and explicit opt-in}
  Gate -->|mock| Rules[Local rule simulation]
  Gate -->|live test| Clean[Minimize customer text]
  Clean --> SDK[Async OpenAI Responses API]
  SDK --> Plan[Typed plan]
  Rules --> Plan
  Plan --> Checks[Evidence checks and mandatory escalation]
  Checks --> Render[Approved language renderer]
  Render --> Lock[Recheck permissions and revision]
  Lock --> DB[(Versioned result and audit)]
  DB --> Human[Human review]
~~~

## Modules

All intelligence modules live under services/intelligence. routes.py dispatches the seven endpoints. store.py reserves requests and commits results. client.py calls the official SDK. analyze.py supplies the offline simulator. extract.py parses local facts, redacts inputs and resolves dates. rules.py provides mandatory holds. validate.py reconciles missing details and produces a Result. generate.py renders approved phrases. contracts.py defines Pydantic contracts. prompts.py stores versioned instructions. usage.py enforces configuration and calculates totals.

Async endpoints use short worker-thread transactions for blocking database calls. The model request occurs outside both transactions. After the await, an assignment change, stale revision or revocation blocks the application of the result. Unexpected termination can leave a pending row. A later request by the same actor on the same message releases a lease older than 180 seconds. Check unresolved leases after a membership change.

## HTTP contract

| Method | Path | Result |
|---|---|---|
| POST | /api/ai/analyze | Update analysis, keep the editor's draft |
| POST | /api/ai/generate-draft | Generate the analysis and a new saved suggestion |
| POST | /api/ai/regenerate | Explicit alternative revision |
| POST | /api/ai/validate | Check the current saved reply, no provider call |
| GET | /api/ai/status | Mode, readiness, model and configured limits |
| GET | /api/ai/usage | Caller’s visible usage for the UTC day and current minute |
| GET | /api/ai/history/{email_id} | Up to 50 latest scoped attempts, statuses and validated versions |

Example POST body for mock processing:

~~~json
{"email_id":"M0001","version":1,"confirm_live":false,"replace_draft":false}
~~~

Extra keys, including an organization or body, are rejected. Use the current version returned by the workspace. A single request plans both analysis and wording. Analyze preserves the editor. Generate or regenerate runs a fresh combined request and updates the editor. No outbound send operation exists.

## Persistence

The [Phase 4 migration](../supabase/migrations/20261224213045_ai_intelligence.sql) adds ai_runs, actor/time indexes, a partial unique operation key and RLS. It allows scoped updates to inquiry_classifications and extracted_requirements. Each successful write updates email_threads.snapshot and the corresponding relational records. Generated body revisions go to response_drafts. Actor, reference and revision events go to audit_logs. Refusals and invalid outputs store sanitized failure metadata only. SQLite retains the same history concept in a local table and the thread activity array. PGlite exercises the PostgreSQL path without claiming hosted verification.
