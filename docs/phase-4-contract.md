# Phase 4 contract

All AI routes operate on the authenticated workspace. POST /api/ai/analyze, /generate-draft, /regenerate and /validate accept email_id and version. The first three accept confirm_live. Draft replacement requires replace_draft. No customer text or organization can be supplied. Validate checks the stored draft. GET /api/ai/status, /usage and /history/{email_id} expose configuration without keys, measured usage and authorized versions.

A successful processing request increments the optimistic revision once. Concurrent edits take precedence over an outstanding generation. Analysis never replaces an edited response. Approvals still require the existing explicit decision endpoint. A simulated inbound reply invalidates prior active AI evidence.

Tests must cover denied access, isolation, duplicate work, failure modes, redaction, protected edits, manager holds and structured validity. Offline evaluation uses only new development scenarios. No hosted calls or evaluation labels in runtime.
