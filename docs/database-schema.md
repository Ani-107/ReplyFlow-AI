# Phase 6 and Phase 8 persistence

Two additive migrations extend the existing five. The follow-up migration creates follow_up_policies, follow_up_rules, simulation_sessions, follow_up_schedules, follow_up_attempts, follow_up_drafts, follow_up_events, scheduler_jobs, scheduler_execution_logs and customer_contact_preferences. Composite keys scope sessions, items and organization. Actor-specific simulations are separate from the existing follow_ups staff reminder table. Schedules project status, policy, attempt, last outgoing reference, reason and approval ID. Job times are timestamptz. Event, attempt, draft and execution records have insert and read access only for the scoped runtime actor. Every simulation row requires simulated=true.

The review migration adds organization_approval_policies and workflow_events. Existing email_threads, response_drafts, approval_history, ai_runs and audit_logs remain authoritative for the earlier features. Workflow snapshots normalize by organization, thread and revision and store validation, risk, notes, feedback and checklist in JSONB. The database checks state membership and approval payload conditions. Transition authorization, content and evidence checks run in FastAPI. A separate append-only role-scoped policy history avoids changing the original safety policies. SQLite mirrors these ledgers under immediate transactions for demo use.

Inspect all seven migrations before a new target. Apply only pending changes to an existing development tenant after verifying its reference. No hosted migration was applied.

# Phase 5 data model

Migration 20261224231958_knowledge_retrieval.sql assumes the vector extension lives in extensions. It adds publication permission for authorized runtime managers. The tenant, document code and numeric version identify an immutable source via knowledge_documents and knowledge_document_versions. The source stores title, category, approval and effective date. document_ingestion_jobs tracks version status, expiration, timestamp and actor. knowledge_chunks stores stable ID, ordinal, section, digest, content, model, dimension, vector and English search terms. GIN supports lexical search. Cosine uses exact scans. retrieval_logs stores actor-scoped counts and timing. Three new tables enforce RLS.

Citations are snapshots in ai_runs.result and the current thread, bound to the generation revision. The current index fingerprint is rechecked before approval. Evaluation data remains outside the runtime database. No existing tables or policies are removed. See [architecture](rag-architecture.md).

Phase 4 supersedes earlier AI plans. See [architecture and endpoints](ai-architecture.md), [setup](openai-integration.md) and [verification](phase-4-test-report.md). Keep AI_MODE=mock by default. Never include evaluation answers in application assets or run paid checks without explicit opt-in.

# Phase 3 implemented PostgreSQL schema

[ERD](database-erd.md) · [Relational migration](../supabase/migrations/20261224211141_replyflow_core.sql) · [Access policies](../supabase/migrations/20261224211142_replyflow_access.sql) · [Assignments and review cycles](../supabase/migrations/20261224211343_assignment.sql)

All application tables have UUID primary keys, created_at and updated_at timestamps. Profiles use the Auth UUID. Organization-scoped tables have an org_id reference and a unique (org_id,id) key. Scope-bearing foreign keys prevent mixing customers, members and threads across tenants. Sensitive permission checks and employee visibility are enforced by SQL and FastAPI.

| Tables | Identity and use |
|---|---|
| organizations, profiles, organization_members | Unique workspace slug, one profile per Auth user and a single role per user and organization with an active flag |
| customers, email_threads, emails | Unique external references within each business. The assigned membership and customer must share the organization. Primary input has a partial unique index. Additional simulated inbound events are retained as context |
| inquiry_classifications, extracted_requirements | One current synthetic classification and extraction per thread |
| response_drafts, approval_history | Append-only revisions for application users. A decision binds a reviewer to a revision. Only one approval per thread and inbound cycle |
| follow_ups | One scheduled or cancelled reminder per thread. Rescheduling updates the existing task |
| knowledge_documents, knowledge_document_versions | Unique document code and revision. Only approved content has an effective date |
| evaluation_runs, evaluation_results | Actor and timestamp with unique numerical metrics per run. No ground truth |
| audit_logs, integration_settings | Minimized events and provider flags. Gmail and OpenAI cannot be enabled through this schema |

For compatibility email_threads.snapshot retains the complete UI read model. The Python repository updates this projection alongside relational workflow rows under a transaction and revision lock. Do not manually update one side of the projection. This is a transitional design for synthetic data. A future sync worker would need reconciliation before independent writes. Delivery, live provider credentials and production retention jobs remain out of scope.

## Original Phase 0 proposal for reference

# Logical PostgreSQL schema

Proposed design, no migrations. UUID id primary keys and UTC timestamptz created_at throughout. Every business-owned row carries non-null business_id and unique (business_id, id). All references between tenant rows include business_id, even when omitted below. U means unique within the business. Use explicit nullability for optional observations, never sentinel values.

| Table | Principal columns | Constraints and purpose |
|---|---|---|
| businesses | name, timezone, paused, retention_days, reminder_delay_hours | IANA timezone, reminders disabled if delay null |
| memberships | user_id, role, active | U(user_id), references Supabase Auth user, owner/manager/coordinator |
| mailboxes | provider, account_ref, token_secret_ref, cursor, last_sync_at, state | U(provider, account_ref), one active per pilot tenant, prevent cross-tenant mailbox reuse |
| threads | mailbox_id, external_thread_id, owner_membership_id?, inbound_seq, version, status, outcome? | U(mailbox_id, external_thread_id), monotonic counters |
| messages | thread_id, mailbox_id, external_id, direction, received_at, sender_ref, subject, body_ref | U(mailbox_id, external_id), composite FK enforces thread mailbox |
| analyses | thread_id, inbound_seq, model, prompt_version, schema_version, fields_json, flags, intent, supersedes_id? | Append predictions and attributed corrections separately |
| knowledge_versions | topic, revision, approved_text, scope, state, valid_from, valid_until?, publisher_id | U(topic, revision), immutable published text |
| drafts | thread_id, inbound_seq, kind, revision, analysis_id, recipient, subject, body, digest, state | U(thread_id, inbound_seq, kind, revision), kind reply or follow_up |
| citations | draft_id, knowledge_version_id, claim_index, excerpt_range | U(draft_id, claim_index, knowledge_version_id) |
| approvals | draft_id, reviewer_id, digest, decided_at, invalidated_at? | One active approval per draft, reviewer references membership |
| deliveries | thread_id, inbound_seq, kind, approval_id, message_key, state, provider_id?, accepted_at? | U(thread_id, inbound_seq, kind), U(message_key) |
| attempts | delivery_id, approval_id, ordinal, started_at, result, error_code? | U(delivery_id, ordinal), preserve prior attempts |
| reminders | thread_id, inbound_seq, initial_delivery_id, due_at, state, owner_id | U(thread_id, inbound_seq), one task per cycle |
| suppressions | mailbox_id, recipient_key, reason, active | U(mailbox_id, recipient_key), lookup before send |
| jobs | operation, dedupe_key, state, available_at, lease_until?, tries | U(operation, dedupe_key), scoped resource IDs only |
| request_keys | actor_id, route, key, payload_digest, result_ref | U(actor_id, route, key), reject key reuse with different input |
| audit_events | actor_type, actor_id, action, resource_type, resource_id, thread_id?, correlation_id, safe_metadata | Append only, order by time and event sequence |
| eval_runs | dataset_version, configuration, mode, scores, gate_status | Synthetic evaluation only |
| eval_results | run_id, case_key, expected, observed, failure_codes | U(run_id, case_key), synthetic only |

## Integrity and access

- Composite references must also bind draft, approval and delivery to the same thread and cycle. A replacement approval may rebind a cancelled, never-submitted intent under lock. Preserve history in events. Sent or unknown intents cannot be replaced. Never release uniqueness by deleting a failed attempt.
- Scope row-level SELECT and WITH CHECK policies to an active membership and operation-specific role. Deny direct client writes to approvals, audit, jobs and deliveries. Use restricted non-bypass database roles and transaction-local verified identity. Worker claims use tightly scoped procedures. Test pooled-session reuse and forged IDs.
- Index threads by (business_id, status, updated_at), messages by (business_id, thread_id, received_at), pending reminders by due_at, runnable jobs by available_at, and events by (business_id, thread_id, created_at). Maintain updated_at on mutable records.
- Start with PostgreSQL full-text search over approved versions. Add tenant-bound chunks and pgvector only after measured retrieval gaps. Apply eligibility filters before ranking.
- Protected body references resolve only within tenant scope. Purge content and derived fields together under approved retention policy. Preserve minimized delivery deduplication records through the replay window.
