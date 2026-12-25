# Development roadmap

Sequence is proposed. No implementation work is authorized by this document.

| Phase | Deliverable and dependencies | Test and evaluation exit |
|---|---|---|
| 0 · Plan | Requirements, design, templates and local inventory | Check file set, links, requirement coverage and synthetic examples. No runtime claims |
| 1 · Offline slice | Resolve Git location, pin web and Python dependencies, prepare Playwright browser | Pass the milestone below, review fixture labels and record mock results |
| 2 · Persistence | Local PostgreSQL and Supabase-compatible Auth test setup, migrations and tenant policies | pytest migration, isolation, restore, lease and race tests. Repeat browser journey and fixture suite |
| 3 · Grounding | Knowledge editor, lexical retrieval, evaluation center and later authorized synthetic Responses API runs | Compare holdout results to gates, test expiry, malformed output, injection and human edits |
| 4 · Integration | Dedicated test mailbox, OAuth approval, scheduler, dashboards and controlled staging infrastructure | Rehearse revocation, duplicate polling, ambiguous delivery, emergency pause, accessibility and load. Rerun all safety cases |
| 5 · Pilot | Approved data terms, trained users, verified guidance and rollback owner | Shadow review, supervised pilot, weekly quality sampling and KPI decision |

## First implementation milestone

One coordinator opens a preloaded quote inquiry, claims it, checks intent and sourced missing details, edits a clarification, approves the saved revision and sees one simulated sent record. Advance fake time to show one follow-up task. Import a reply and see it cancelled. A manager can trace the history.

Build only the local web views, FastAPI contracts, in-memory repositories, rule checks, fake identities, scripted AI, mailbox spy and fake clock needed for this path. Seed a second business with overlapping identifiers. Display a persistent simulation banner. No live credentials, cloud or model calls.

Definition of done — pytest covers replay, stale approval, tenant denial, missing evidence, scheduler overlap and unknown send. Playwright covers the happy path, rejection, keyboard review and cancellation. Confirm zero external requests at runtime, one simulated delivery and matching audit events. Document reproducible startup and test commands after implementation.

## Proposed pilot and staff training

1. Owner confirms data terms, exclusions, service guidance, escalation backup and business timezone. Collect two weeks of manual baseline using approved aggregate measures.
2. Train staff in a 45-minute synthetic session. Practice claiming a thread, verifying evidence, rejecting an invented quote, handling an opt-out and escalating a complaint. Managers rehearse pause and reconciliation. Require independent completion of all safety tasks before access.
3. Run one week of shadow review without sending. Manager reviews every flagged case and a daily sample of routine drafts. Resolve disagreements before enabling supervised use.
4. If separately authorized, run two weeks with one mailbox, two coordinators and one manager. Assign a single sending channel per thread to avoid parallel manual replies. Start with routine clarification only. Review outstanding jobs at each shift change.
5. On a critical incident pause dispatch, reconcile unknown work before manual handling, revert to the shared inbox and retrain after corrective tests. Use the [pilot decision](business-impact-metrics.md) before expanding.

## Dependencies and risks

| Risk | Owner | Mitigation |
|---|---|---|
| Incomplete guidance | Manager | Require source owner and expiry, restrict claims |
| OAuth approval delay or unavailable test tenant | Engineering | Continue provider contract tests offline |
| Staff review bottleneck | Operations | Monitor queue age and assign backup |
| Delivery ambiguity or mailbox drift | Engineering | Hold unknown sends, reconcile and alert |
| Low sample volume or seasonal mix | Product | Extend observation and report uncertainty |
| Model drift or rising cost | AI lead | Pin versions, rerun gates, cap usage and revert to templates |
