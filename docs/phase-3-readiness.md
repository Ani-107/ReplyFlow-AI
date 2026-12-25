# Phase 3 integration readiness

## Ready locally

- [x] Versioned synthetic guidance with an immutable approved baseline and separate editable revisions.
- [x] Reproducible, stratified inputs, separate ground truth and additional behavioral challenge cases.
- [x] Existing mock workflows, offline tests, browser coverage and a relational staging schema.
- [x] Aggregate overview separated from simulated classifications.

## Before a model experiment

- [ ] Have two reviewers adjudicate labels, particularly urgency, ambiguous requests and compound intents. Record disagreement. Freeze a new dataset version before changing answers.
- [ ] Restrict generator and answer access to evaluation operators. The full demo shows unlabeled held-out inputs. Use a development-only workspace for tuning and rotate exposed holdouts before a blind benchmark.
- [ ] Define a typed prediction contract, citation spans, retrieval eligibility, redaction rules and safe failure routes. Preserve the mock adapter. Keep all delivery capabilities outside model tools.
- [ ] Implement an offline scorer and compare against the simulated baseline. Establish critical-case gates and independent review before any promotion.
- [ ] Add manager publication, audit and invalidation of stale citations before using edited policy text for generation.
- [ ] Obtain explicit authorization, server credentials, data handling approval, provider checks and spend limits before any external processing.

## Before multi-user or live use

- [ ] Implement authenticated memberships, tenant policies, durable jobs, backup recovery and isolation tests in a dedicated database environment. SQLite staging does not establish production isolation.
- [ ] Require integration-specific authorization, controlled mailboxes, delivery reconciliation and an emergency pause. No provider or deployment is enabled by this checklist.
