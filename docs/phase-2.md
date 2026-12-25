# Phase 2 • local simulation architecture

Stories 01–09 extend the existing demo. Acceptance requires 500 synthetic messages, paging after filtering, visible history, editable knowledge with revision conflicts, real count aggregation and evaluation isolation. Existing approve, reject, escalation and reminder tests remain mandatory.

~~~mermaid
flowchart LR
  Generator[Offline generator] --> Inputs[Customer JSONL]
  Generator --> Labels[Offline evaluation files]
  Generator --> Counts[Aggregate manifest]
  Inputs --> Adapter[Local fixture adapter]
  Counts --> API[FastAPI]
  Adapter --> DB[(SQLite)]
  Knowledge[Approved document JSON] --> DB
  DB --> API
  API --> Web[Next.js]
  Labels --> Tests[Offline validation only]
~~~

GET /api/state retains the Phase 1 fields and adds documents with immutable versions and a dataset summary. POST /api/knowledge/{key} takes version and text. It appends a local draft under a transaction, returning 409 on stale writes. No draft is automatically approved. The approved reference set stays pinned for evaluation. The scripted response guide remains independent of draft edits. No general file-serving or scoring endpoint.

Primary messages carry email_id, customer_id, thread_id, name, email, subject, body, received, conversation_history and status. History is nested context, excluded from primary counts. Ingestion uses a separate SQLite file to preserve Phase 1. The local reviewer remains a fixed identity. No Supabase, LLM or provider client runs.

## Runtime and offline boundaries

services/simulation.py reads messages.jsonl, extracts a handful of facts and routes with regular expressions. The dashboard derives the leading categories and date bins from loaded records. The UI searches before slicing 25 rows per page. All 500 messages are in memory. An initial seed shifts timestamps by one constant offset to anchor the most recent message four minutes before startup. History intervals are preserved. Simulated holds, approvals and reminders layer on top of initial inquiry statuses. The static files stay unchanged.

SQLite is local and single-user. Knowledge revisions are scoped by tenant, ID and version. Approved version 1 has an effective date. Drafts carry a creation timestamp and no effective date until future publication. The [staging SQL](import-schema.sql) is a tested import target, separate from the current JSON-backed repository.

The generator writes customer inputs and aggregate counts into data. It writes split membership and answers only into evaluation. A separate offline process should join predictions to ground-truth.jsonl by email_id after inference. Edge inputs and edge answers use X-prefixed IDs. Never pass labels, splits or generator source to an inference worker. There is no scored model in Phase 2.
