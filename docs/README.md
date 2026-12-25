# ReplyFlow AI documentation

[Case study (PDF)](portfolio/ReplyFlow-AI-Case-Study.pdf) · [How I built it](portfolio/README.md) · [Public setup and testing](../README.md#run-locally)

The project uses a fictional cleaning business. The [repository overview](../README.md) describes the current public build. Phase notes preserve earlier design decisions, including private validation and potential cloud deployments. Those plans do not establish live integration or customer adoption.

| Question | Start here | Check the implementation |
| --- | --- | --- |
| Whose problem does this address? | [Problem assumptions](problem-and-assumptions.md) · [Personas](user-personas.md) | [Synthetic inbox](../data/messages.jsonl) |
| What did the MVP prioritize? | [Product requirements](product-requirements.md) · [Stories](user-stories.md) | [Acceptance cases](acceptance-criteria.md) |
| How should success be measured? | [Pilot metrics](business-impact-metrics.md) · [Roadmap](development-roadmap.md) | [Dashboard](../apps/web/app/dashboard.tsx) |
| How does the application fit together? | [System design](system-architecture.md) · [API contracts](api-contracts.md) | [Frontend](../apps/web) · [Backend](../services/main.py) |
| How does a suggestion use approved facts? | [Retrieval](rag-architecture.md) · [Citation checks](citation-validation.md) | [Knowledge catalog](../data/knowledge.json) · [Retrieval tests](../services/test_rag.py) |
| Who can approve a reply? | [Review workflow](approval-workflow.md) · [Escalation](escalation-management.md) | [Review service](../services/reviews.py) · [Safety tests](../services/test_audit.py) |
| When should reminders stop? | [Follow-up rules](follow-up-rules.md) | [Engagement tests](../services/test_engagement.py) |
| How is tenant access checked? | [Database security](database-security.md) · [Access control](access-control.md) | [Migrations](../supabase/migrations) · [Local harness](../services/check_database.py) |
| What do the scores mean? | [Evaluation strategy](evaluation-strategy.md) · [Scoring limits](phase-9-remediation.md) | [Offline summary](../services/snapshot.json) |
| What is still pending? | [Release scope](phase-10-verification.md) · [Gmail plan](future-gmail-integration.md) | [Manual verification workflow](../.github/workflows/ci.yml) |
