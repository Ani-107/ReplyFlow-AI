# Phase 3 application contract

The default is local mock. Set matching server and browser modes to supabase for authenticated operations. The same /api/state response adds account (user, role, organization, memberships and recent events depending on permissions), integration status and aggregate evaluation runs. Approved is a simulated decision, never a delivery.

Open requires a new open action. Updates still include the displayed revision. A manager can approve a held inquiry with the server-approved clarification only. POST /api/manage accepts profile, organization, member, assignment and evaluate operations. No tenant identifier supplied by a client selects scope. The server pins one organization for each deployment. Authentication alone does not create membership.

Acceptance covers stale writes, approval scope, simulated status, assigned-only visibility, version history, RLS denial, profile updates and idempotent import. Ground truth stays outside the server.
