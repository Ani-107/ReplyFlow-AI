# Synthetic engagement architecture

```mermaid
flowchart LR
 UI[Follow-Up Center] --> API[Authenticated FastAPI]
 API --> Scope[Tenant and assigned thread]
 Scope --> Session[Actor-specific simulation]
 Session --> Provider[MockEmailProvider]
 Provider --> Rules[Eligibility and contact window]
 Rules --> Jobs[Durable schedule]
 Jobs --> Draft[Constrained simulated draft]
 Draft --> Review[Checklist and explicit human approval]
 Review --> Recheck[Separate delivery action and final checks]
 Recheck --> Provider
 Provider --> Timeline[Simulation events and analytics]
```

The existing personal reminder date is preserved separately. Imported synthetic approvals are not delivery receipts. A user explicitly starts a synthetic response for an eligible conversation. This seeds the isolated mock mailbox. No ordinary inbox, customer or live delivery record is mutated by this workflow.

GET /api/follow-ups returns revision, policies, cases, timeline, runs and metrics. Append /policies, /analytics or /M0001 for a subset. Use POST /api/follow-ups/{action} or /api/follow-ups/M0001/{action} with revision, id, optional value and checks. Actions include schedule, generate, regenerate, edit, approve, reject, snooze, reschedule, cancel, escalate and deliver. POST /api/follow-ups/policies takes the complete policy and session revision. POST /api/simulation/{action} supports the same protected contract including advance-time, next-window, process-jobs, customer-reply, automatic, ambiguous, opt-out, booking, failed, unknown and reset.

The simulation uses existing classifications, extracted requirements, service context, prior contact and approved document metadata. It assembles constrained synthetic text. It does not invoke a new live model or quote factual policies. Reference IDs are internal context. Phase 4 inference remains a separate explicitly authorized action.

[Rules](follow-up-rules.md) · [Scheduler](scheduler-design.md) · [Replies](customer-response-detection.md) · [Playground](follow-up-simulation.md) · [Analytics](follow-up-analytics.md) · [Provider boundary](future-gmail-integration.md)
