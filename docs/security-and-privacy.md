# Security and privacy design

Proposed controls pending security and privacy review. No compliance determination has been made.

| Threat | Control | Verification |
|---|---|---|
| Cross-business disclosure | Validate Supabase Auth signature, issuer, audience and expiry server-side. Resolve active membership per request. Apply RLS, composite foreign keys and tenant-specific storage paths | Swap resource IDs, roles, job contexts and pooled connections |
| Browser or email injection | Render plain text, disable remote content, escape previews, reject header newlines and unsafe recipients. No model tools | Malicious HTML, fake instructions, pasted headers and links |
| Session theft or forged requests | Server-managed Secure, HttpOnly, SameSite cookies, CSRF token and origin checks for mutations. Require stronger authentication for owners before live use | Replay expired sessions, cross-origin forms and revoked users |
| Credential exposure | Managed secrets, short-lived runtime identities, encrypted mailbox grants, separate migration access. No secrets in browser variables, logs or source | Scan commits and bundles, rehearse rotation and revocation |
| Unapproved delivery | Digest covers business, mailbox, thread, inbound sequence, kind, recipient, subject, body and source versions. Only an authorized person can approve | Mutate each field, revoke role, expire evidence and replay |
| Audit tampering | Append within the domain transaction. Deny update and delete to app roles. Separate protected archive and retention administrator | Force audit failure, verify rollback and access history |

## Data lifecycle

- Pilot data inventory includes customer addresses, correspondence, property details, derived fields, drafts, decisions and provider identifiers. Minimize to service needs. Avoid exact addresses in generation. Hold keys, door codes and payment data outside the model pipeline.
- Encrypt transport, storage and backups. Separate application content from operational logs. Log internal IDs, timing, decision codes and versions only. Disable body capture in tracing, analytics and error reporting.
- Proposed review periods are 30 days after closure for content and derived drafts, 90 days for minimized audit events. Confirm lawful basis, notice, vendor terms, geography, retention, backups and deletion exceptions with the business before live processing. Block live mode until decided.
- Authorized owner verifies access or deletion requests, scopes lookup by tenant, purges content, caches, retrieval indexes and derived fields, tracks backup expiry and documents minimal permitted suppression records. Reapply deletions after restoration.
- Keep synthetic evaluation data separate. Never copy pilot messages into fixtures or training sets.

## Incident procedure

Owner pauses sending and sync for affected tenants. Engineering isolates compromised identities, revokes grants and preserves restricted evidence. Reconcile in-flight sends before restarting. Privacy lead assesses affected parties and required notifications. Resume after root cause review, credential rotation as needed, regression tests and owner sign-off.
