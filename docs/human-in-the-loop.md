# Human review architecture

The audited baseline contained Next.js, FastAPI, the 500-record synthetic workspace, Supabase adapters, AI run history, policy indexing and simulated decisions. It contained no separate Phase 6 workflow. Phase 7 is deliberately deferred. All verification used local fixtures. The production database, hosted identities and model entitlement remain unverified.

```mermaid
flowchart LR
 Inbox --> Queue[Approval Queue]
 Queue --> Review[Three-panel review]
 Review --> Gate[Verify identity, assignment and revision]
 Gate --> Risk[Mandatory risk rules]
 Risk --> Evidence[Check wording and current sources]
 Evidence --> Human{Checklist and role}
 Human -->|Blocked| Edit[Correct or regenerate]
 Edit --> Review
 Human -->|Sensitive| Manager[Escalation Center]
 Manager -->|Safe acknowledgment only| Decision
 Human -->|Eligible| Decision[Record decision and hash]
 Decision --> Log[Append-only event and history]
 Decision --> Stop[Unsent]
```

The web proxy exposes GET /api/reviews, GET /api/reviews/M0001 and POST /api/reviews/settings. The queue response includes escalation, analytics, redacted feedback export and actor-scoped activity. Each review includes findings, version history and checklist. POST /api/threads/1 accepts action, value, version, checks, category and note. Reuse the existing AI generate and regenerate endpoints. No transport route exists.

[Workflow](approval-workflow.md) · [Permissions](approval-permissions.md) · [Risk](risk-classification.md) · [Guardrails](guardrails.md) · [Escalation](escalation-management.md) · [Versions](draft-versioning.md) · [Audit](audit-trail.md) · [Feedback](human-feedback.md) · [Analytics](approval-analytics.md)
