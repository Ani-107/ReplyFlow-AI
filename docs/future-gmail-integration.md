# Phase 7 readiness checklist · deferred

The EmailProvider protocol defines message listing, thread retrieval, new-reply detection, latest outgoing lookup, synthetic inbound, approved simulated delivery and delivery status. MockEmailProvider is the sole running implementation. GmailEmailProvider fails closed. Neither approval nor simulation exposes an actual transport action.

Before any separately authorized Phase 7 work:

- Verify the hosted development tenant, assignments and audit policies using restricted test identities.
- Design a separate live receipt store and explicit provider selection. Never translate a simulated success into a live receipt.
- Define minimal OAuth access, rotation, revocation, identity binding and retention.
- Map immutable provider message IDs and thread cursors. Test duplicate, delayed and out-of-order events, bounces, vacation replies and opt-outs.
- Separate immutable approval from an explicit delivery command. Revalidate revision, approval expiry, contact preference and customer responses at dispatch.
- Establish an idempotent outbox, reconciliation for uncertain outcomes, incident response and a delivery kill switch.
- Require separate authorization before enabling any network transport. No credentials or Google Cloud setup are needed for this delivery.
