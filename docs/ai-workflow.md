# Grounded inquiry workflow

Use a fixed pipeline. The model has no mailbox tools, database credentials, scheduling authority or ability to approve. Defer the Agents SDK until a measured need for orchestration appears.

## 1. Prepare and analyze

Normalize plain text, isolate quoted history, cap size and exclude attachments. Treat subjects, signatures, links and retrieved prose as untrusted data. Never fetch embedded URLs. Replace personal identifiers with scoped placeholders before model use. Route access codes, payment details, safety incidents, disputes and suspected instruction injection to a manager before generation.

Propose OpenAI Responses API with strict Structured Outputs validated again by Pydantic. Forbid extra keys. Require all keys, using null for unknown values. Reject invalid enums, impossible counts and references outside the input. Store versions and reason codes, never private reasoning.

| Output | Shape and interpretation |
|---|---|
| intent | quote, booking_request, reschedule, cancellation, complaint, general, other |
| fields | service, property_type, bedrooms, bathrooms, area, preferred_date_text, frequency, special_requests. Each has typed value or null and supporting message ID plus source span or null |
| flags | List of uncertainty, conflict, sensitive, injection, unsupported_language, opt_out |
| missing | Field keys proposed by model, recomputed against business rules |
| draft_plan | Ordered clarification keys and approved statement IDs, or null |

Keep customer preferences distinct from business commitments. A date phrase remains verbatim until confirmed. An explicit correction supersedes an old fact. Unresolved contradictions require review.

## 2. Retrieve and compose

Query current tenant and service scope for published, effective versions using lexical search. Return at most five eligible excerpts with version IDs. Conflicting, missing or expired support for a requested commitment triggers escalation. Do not relax filters on empty results.

For MVP, generate a constrained response plan. Server renders approved greeting, selected verbatim service statements and allowlisted clarification questions. Never infer a rate, policy or available slot from customer text. No calendar means no slot confirmations. Bind commercial statements to exact approved text and applicability checks. Free edits outside approved templates require manager review and conversion to supported content before dispatch. Revalidate after edits and at send time.

## 3. Decide and recover

Rules take the union of deterministic and model risk flags. Opt-out immediately suppresses reminders and holds outbound contact. Sensitive or uncertain requests go to manager review. Missing ordinary details alone permit clarification. Refusal, truncation, timeout or failed schema validation leaves a visible manual task. Retry transient analysis errors at most twice against the same input version. Never use partial output.

**Synthetic walkthrough** — “Can you deep clean a two-bedroom flat?” yields service deep clean, property flat, bedrooms 2 and other values null. If locality and bathrooms are required, a safe preview is “Thanks for getting in touch. Which area is the flat in, and how many bathrooms does it have?” A reviewer checks recipient, wording and source before approval. This is an expected example, not a model result.
