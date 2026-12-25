Phase 4 supersedes earlier AI plans. See [architecture and endpoints](ai-architecture.md), [setup](openai-integration.md) and [verification](phase-4-test-report.md). Keep AI_MODE=mock by default. Never include evaluation answers in application assets or run paid checks without explicit opt-in.

Phase 3 exposes the [local and Supabase API contract](phase-3-contract.md). The versioned production routes below are the original design proposal.

# Proposed HTTP contracts

JSON under /v1. Browser uses same-origin Next.js server routes. FastAPI verifies the forwarded user session and active membership for /businesses/{bid} (B below). A path ID selects context only. UUID identifiers, RFC 3339 UTC timestamps, opaque tenant-bound cursor, default 25 and maximum 100 rows. Return {items,next_cursor} for collections.

All business mutations require Idempotency-Key. For updates to existing resources send If-Match with the last ETag. Include target and version in request digest. Replay identical completed requests before checking freshness, after authorization. Different input with same key returns 409. New creates return 201, asynchronous work 202 and other successes 200.

| Method and path | Request → response | Minimum role |
|---|---|---|
| GET B/dashboard | from,to → counts, percentiles, denominators, mode | Manager |
| GET B/threads | status,owner,cursor → thread summaries | Coordinator |
| GET B/threads/{id} | → messages, facts, flags, draft, citations, reminder, version | Coordinator |
| PATCH B/threads/{id} | owner_id, status, outcome or corrected_fields → updated thread | Coordinator |
| POST B/threads/{id}/analysis | kind → job_id | Coordinator |
| GET B/jobs/{id} | → state, result_ref or safe error | Coordinator |
| POST B/threads/{id}/drafts | kind, subject, body, citation_ids → new immutable revision | Coordinator |
| POST B/drafts/{id}/decisions | action, digest, reason_code → decision_id, delivery_id if approved | Coordinator |
| POST B/threads/{id}/resolution | reason_code, evidence_ids → review state | Manager |
| POST B/threads/{id}/reminders | due_at → reminder | Coordinator |
| PATCH B/reminders/{id} | action snooze or cancel, due_at if snoozed → state | Coordinator |
| GET B/knowledge | topic, cursor → authorized versions | Coordinator |
| POST B/knowledge | topic, scope, text, validity → unpublished version | Manager |
| POST B/knowledge/{id}/state | publish or retire → state | Manager |
| POST B/evaluations | dataset_version, config_id → run_id | Manager |
| GET B/evaluations/{id} | baseline_id → scores, case differences, gates | Manager |
| GET B/settings | → timezone, pause, mode, sync health | Coordinator |
| PATCH B/settings | paused, timezone, reminder_delay_hours → settings | Owner |
| PATCH B/memberships/{id} | role, active → membership | Owner |
| POST B/mailbox/connect | → short-lived consent URL, live only | Owner |
| POST B/mailbox/disconnect | → disabled state | Owner |
| GET B/audit | thread_id, from, to, cursor → events | Manager |
| POST B/deliveries/{id}/reconcile | evidence_ref, confirmed_result → reviewed status | Manager |

## Review example

Synthetic POST B/drafts/{id}/decisions with If-Match matching the draft ETag and a fresh request key. Digest is abbreviated for illustration.

~~~json
{"action":"approve","digest":"example-revision-digest","reason_code":"reviewed"}
~~~

~~~json
{"decision_id":"11111111-1111-4111-8111-111111111111","delivery_id":"22222222-2222-4222-8222-222222222222","state":"queued","mode":"mock"}
~~~

Reject and escalate require reasons and create no delivery. Approval uses the stored recipient and body. There is no public send endpoint. GET /v1/oauth/google/callback consumes a single-use state bound to owner, tenant and session. Internal scheduler POST /internal/tick accepts authenticated service identity only and deduplicates by time bucket and task.

## Errors

Return {error:{code,message,request_id,retryable}} without payload echoes. Use 401 invalid session, 403 insufficient role, 404 missing or foreign resource, 409 state conflict or blocked evidence, 412 stale revision, 422 invalid input, 429 throttling and 503 unavailable dependency. Refresh on stale data. Retry transient HTTP failures with the original key. Check queued work before initiating another decision.
