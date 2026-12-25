# AI safety and privacy

## Trust boundaries

- Supabase mode requires the existing server-confirmed Auth identity, active membership, assigned thread or manager/admin visibility and SQL RLS. The server derives tenant and message content from storage. The client supplies only identifiers, version and explicit confirmation flags.
- Loopback mock mode issues an HttpOnly, SameSite Strict session cookie for a single synthetic reviewer on workspace load. This is a demonstration identity, not a real user login. The mock database cannot call a live model. Never expose the mock stack publicly.
- A live request requires server mode, an available configured model, a server-side key and confirm_live=true. Only five original synthetic inputs are permitted. The stored subject, sender, body and prior text must match the frozen seed file. Protect the seed file from modification.
- The SDK receives no customer name or email fields. Recognized names, telephone numbers, street addresses, references, ZIP codes, URLs and email-like strings are removed from the bounded input. Redaction is heuristic. Do not process real mail. The SDK sends store=false and no tools. Store=false does not establish zero provider retention.
- Ground truth, split assignments and the evaluator are offline artifacts. Neither the runtime adapter nor prompts import them. No customer text, credentials or raw model errors belong in telemetry. Validated facts and suggested copy are business records, protected by the same tenant scope as the original.

## Mandatory holds

Damage, legal threats, refund and billing disputes, safety risks, serious complaints, private requests, policy contradictions, uncertainty around high-impact decisions and untrusted commands raise a manager hold. A model can request a hold but cannot remove a rule-based one. Suspected prompt overrides and spam suppress drafting. An uncertain date remains unresolved. The operator checks the raw message, the extracted facts and the reason. Formal policy conflict detection across document versions is deferred to Phase 5. Current rules check explicit conflicting language, reports and model uncertainty.

Routine responses use preapproved clarification or acknowledgment options. No raw model prose is used as a customer-facing commercial claim. AI cannot approve, send, change a booking, issue a refund or update credentials. Existing manager-only acknowledgments and human approvals stay simulated. Unsupported human edits may be saved but are blocked at approval.

## Failure behavior

Save local edits before analysis. Replacing a saved human draft requires confirmation. A newer database revision wins over a late response. A failed request leaves the prior editor content intact. On uncertainty or unusual output, stop, escalate and inspect the authorized history. Before broader use add a formal retention policy, adversarial regression suite, policy publication controls and per-tenant spend enforcement.
