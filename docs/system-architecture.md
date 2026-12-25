Phase 4 supersedes earlier AI plans. See [architecture and endpoints](ai-architecture.md), [setup](openai-integration.md) and [verification](phase-4-test-report.md). Keep AI_MODE=mock by default. Never include evaluation answers in application assets or run paid checks without explicit opt-in.

# Phase 3 runtime paths

~~~mermaid
flowchart LR
  Browser --> Next[Next.js session proxy]
  Next -->|Supabase mode| Auth[Supabase Auth]
  Next -->|allowlisted API paths| API[FastAPI]
  API -->|check bearer identity| Auth
  API -->|local mock only| SQLite
  API -->|verified subject and restricted role| PG[(Supabase PostgreSQL with RLS)]
  Import[Isolated seed process] --> PG
  Input[Customer JSONL and knowledge] --> Import
  Answers[Offline labels] --> Tests[Validation only]
~~~

Both processes must agree on mode. The backend mounts exactly one adapter. Hosted persistence and identity remain unverified. See [setup](supabase-setup.md), [role controls](access-control.md) and [test evidence](phase-3-test-report.md).

**Current implementation** · See [Phase 2 local architecture](phase-2.md). The cloud topology below remains a proposal.

# System architecture

Use a modular monolith with a separately runnable worker. Sharing Python domain code and one transactional database keeps approval, outbox creation and audit writes consistent. Split services only if observed scaling or access needs justify it.

~~~mermaid
flowchart LR
  Staff[Employees] --> Web[Next.js on Vercel]
  Web -->|server session| API[FastAPI on Cloud Run]
  API --> Auth[Supabase Auth]
  API --> Core[Python domain rules]
  Timer[Authenticated scheduler] --> Worker[Cloud Run worker]
  Worker --> Core
  Core --> DB[(Supabase PostgreSQL with RLS)]
  Worker --> Mail{Mailbox adapter}
  Mail --> Fake[Fixture inbox and fake sent ledger]
  Mail --> Gmail[Gmail OAuth]
  Worker --> AI{Analysis adapter}
  AI --> Stub[Scripted outputs]
  AI --> Model[OpenAI Responses API]
  DB -->|tenant scoped approved sources| Worker
~~~

The diagram shows proposed deployment boundaries. Core runs inside both processes. Mock mode substitutes local identities, repositories, fixtures and a fake clock. No provider fallback when a mock is missing.

## Module boundaries

- Inbox owns normalization, assignment, conversation sequence and sync checkpoints. Knowledge owns approved versions. Analysis reads snapshots and emits proposals only.
- Review owns draft revisions and approvals. Delivery alone has the mail send capability. Follow-ups create review tasks only. Reporting reads scoped events and evaluation reads synthetic cases.
- FastAPI validates Pydantic requests. Next.js with TypeScript, Tailwind CSS and shadcn/ui renders server-authorized views. Workers claim durable jobs with bounded leases. Use database polling before adding a queue service.

## Lifecycle and concurrency

1. Import by mailbox and external ID, ignore self-sent echoes for inbound triggers. Under a thread lock append the new message, increment inbound sequence, invalidate pending approvals, cancel pending reminders and enqueue analysis. Advance checkpoint only after durable import.
2. Write analysis only if sequence still matches. Route to needs_review or escalated. Manager resolution records rationale and evidence. Any change creates a new review revision.
3. Explicit approval locks the thread, checks current version, membership, risks and evidence, then writes approval, unique delivery intent and audit together. Repeated requests return the existing outcome.
4. Dispatcher refreshes mailbox state and locks the thread to recheck latest inbound, recipient, evidence validity, role, pause, suppression and approval digest. Atomically claim queued → attempting before I/O. Never hold a database transaction open across Gmail.
5. Provider acceptance records sent and external ID. A proven pre-submission failure can be requeued with bounded backoff after revalidation. Timeout, crash during attempt or ambiguous response becomes unknown. Freeze the thread for dispatch until a manager reconciles against sent mail using the stable outbound Message-ID and recipient. Absence alone is insufficient proof. Never automatically resend unknown work.
6. After confirmed initial send, optionally schedule one reminder. A due tick creates review work only. Cancel on new reply, opt-out, closure or manual cancellation. Snoozing changes due time in place. No reminder chain after a follow-up.

External delivery and database commits cannot be atomic. A reply or pause arriving after the final check may race with an in-flight send. Record it, alert staff and suppress further automation. A provider acceptance does not establish receipt.

## Operations

Track oldest queued age, stale sync, escalation age, unknown deliveries and provider errors by tenant ID. Alert on any unknown send or failed isolation check. Pause the affected mailbox, reconcile and resume with fresh approvals. Restore backups into an isolated environment with sending disabled and reconcile attempts before enabling workers.
