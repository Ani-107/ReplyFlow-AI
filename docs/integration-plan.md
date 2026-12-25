# Integration readiness

Planning inventory only. No account or credential is needed for the offline milestone. Provider behavior, permissions, regional constraints, pricing and current SDK compatibility must be checked against official documentation before integration.

## Accounts and credentials for later phases

| Service | Responsible party and prerequisites | Readiness test before enabling |
|---|---|---|
| GitHub | Engineering owner, private repository, reviewed CI permissions, short-lived deploy identity | Protected branch, required checks, no secrets in fork jobs |
| Supabase | Platform owner, separate test and production projects, Auth issuer and audience, server Auth key, restricted database connection and isolated migration identity | Verify tokens, sign-out, revocation, RLS and restore drill |
| OpenAI | AI lead, project-scoped server key, approved model ID, usage limits and data-handling sign-off | Synthetic schema, refusal, regression, latency and cost tests |
| Gmail | Business owner, dedicated test mailbox, Google Cloud project, Gmail API, OAuth consent, web client ID and secret, exact redirect URI | Test grant, refresh, revoke, replay protection, import and controlled send |
| Vercel | Web lead, team and project, GitHub access and server-only backend URL | Preview uses mock mode, verify no secrets in bundles |
| Cloud Run | Platform owner, approved billing, project, region, registry, runtime identities, secret store and key permissions | Private worker, restricted API invocation, health checks and rollback |
| Scheduler | Operations, scheduler identity and expected audience | Unauthorized ticks denied, duplicate ticks harmless |

Use separate service identities and secret references per environment. OAuth grants belong to individual business mailboxes. Store encrypted refresh tokens outside configuration files. No shared personal tokens.

## Mode progression

1. Mock uses synthetic fixtures, local identity, fake clock, scripted analysis and simulated sent ledger. Fail closed on any attempt to reach a provider.
2. Sandbox permits individually authorized adapters with synthetic inputs and test recipients only. Require a server-side recipient allowlist and independent send switch. Keep previews offline.
3. Shadow imports only after explicit business and privacy approval. Disable dispatch and follow-ups. Require separate approval for model processing. Compare suggestions with staff decisions.
4. Live requires a new release decision, authorized tenant, active grant, healthy sync, current approval and enabled delivery switch. Reject mock identities, fixtures and configuration mismatches. No runtime mode changes from the browser.

## Gmail and scheduling checklist

- [ ] Confirm minimum read and send scopes separately, consent requirements and any verification lead time. Avoid mailbox modification. Bind OAuth state to session and tenant, use PKCE and reject reused callbacks.
- [ ] Establish an authorized import start time. Poll incrementally with saved cursors and overlap deduplication. On stale cursor perform bounded resync from the checkpoint window. Hold delivery until reconciled.
- [ ] Match mailbox, thread and reply headers. Suppress automated loops, own messages and opt-outs. Hold recipient mismatches, multiple recipients and unexpected forwarding for review.
- [ ] Disable automatic transport retries for sends. Exercise acceptance followed by timeout, delayed sent-mail visibility, revoked grants, quota errors and worker restart.
- [ ] Proposed scheduler interval one minute. Derive due instants from business timezone and store UTC. Test overlapping ticks and daylight-saving boundaries.
- [ ] Configure spend alerts, rate limits, incident contacts and a tested emergency stop. On disconnect pause jobs, revoke grant and remove token material.
- [ ] Obtain explicit release authorization before provisioning, deployment or live processing. Record accountable owner, test evidence and date for each check.
