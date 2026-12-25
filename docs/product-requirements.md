# Product requirements

**Decision to test** — can staff reduce time to a useful first reply while retaining control over every promise and contact? Start with one fictional residential cleaning mailbox per business, English text and two synthetic tenants for isolation tests.

## MVP capabilities

Each ID maps to the same numbered [story](user-stories.md) and [acceptance case](acceptance-criteria.md). All eleven are in pilot scope. The first milestone covers a subset.

| ID | Module | Required behavior |
|---|---|---|
| 01 | Dashboard | Filter by date, show backlog, response times and overdue work with drill-down |
| 02 | Smart inbox | Group messages by mailbox and thread, deduplicate, assign and filter by owner, status and age |
| 03 | Classification | Suggest intent, flag risk, permit recorded corrections |
| 04 | Extraction | Show sourced requirements, missing fields and conflicts across replies |
| 05 | Drafting | Generate a cited suggestion or safe clarification using approved guidance |
| 06 | Review | Compare original, facts, sources and final text. Edit, reject, escalate or approve exact revision |
| 07 | Follow-ups | Schedule, snooze or cancel one reminder per unanswered cycle. Require fresh approval |
| 08 | Knowledge | Version, publish, expire and retire tenant guidance with accountable owner |
| 09 | Evaluation | Compare synthetic runs by category and inspect regressions |
| 10 | Settings | Manage access, timezone, mailbox health, mode indicators and emergency stop |
| 11 | Audit | Trace decisions and provider outcomes by actor, thread and time |

## Proposed non-functional acceptance targets

- At 10,000 synthetic threads per tenant and 20 concurrent readers, p95 list API latency under 500 ms over 1,000 requests. Queue generation asynchronously and show pending or failed status.
- With healthy dependencies, surface 95% of new messages within five minutes. Display last successful sync. Block sending on a failed freshness check.
- Critical flows keyboard-operable with visible focus, labeled inputs and text status independent of color. Verify manually alongside automated checks.
- No unauthorized disclosures or unapproved sends in release tests. Every state mutation records an audit event or rolls back. Rehearse recovery before live use.
- Separate live, synthetic and shadow metrics. Show empty denominators as unavailable.

## Boundaries and release decision

Exclude automatic sending, calendar booking, dynamic quotes, payments, marketing sequences, attachment analysis, multilingual generation and other channels. Unsupported cases go to staff. No autonomous agent is needed.

Proceed beyond pilot only after [quality gates](evaluation-strategy.md), [business criteria](business-impact-metrics.md) and [operational sign-off](development-roadmap.md). No performance improvement is presumed.
