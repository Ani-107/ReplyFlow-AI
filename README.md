# ReplyFlow AI

**[Read the three-page portfolio case study (PDF)](docs/portfolio/ReplyFlow-AI-Case-Study.pdf)** · [How I built it](docs/portfolio/README.md) · [Run locally](#run-locally) · [Explore the documentation](docs/README.md)

**Mekala Anirudh Yadav** · [@Ani-107](https://github.com/Ani-107)

I built ReplyFlow AI to explore a question for small service businesses. **How can a coordinator reply faster without promising a price, appointment or refund they cannot authorize?**

The prototype brings customer email, business policies and human approval into one workspace. I used AI coding tools to develop the application, write regression tests and investigate failures. I chose BrightNest, a fictional cleaning company, so I could test sensitive situations without handling customer data.

> **Working local prototype** · 500 synthetic inquiries across 11 categories · 16 policy documents · 256 public tests passed locally. AI and delivery are simulated. No API keys are needed.

**[Five reliability improvements](#five-reliability-improvements)** · [Reliability lab](docs/field-lab.md) · [Public checks](checks/public-cases.jsonl) · [Five failures and fixes](docs/field/postmortem.md) · [Measured and simulated results](docs/field/results.json)

![BrightNest approval queue showing an employee review for a quote and manager reviews for unconfirmed dates](docs/portfolio/approval-queue.png)

*The first two requests illustrate the product decision. A coordinator can review a quote request. An unconfirmed Saturday booking needs a manager to check the date.*


## How I built it

1. **Mapped a shared inbox.** I defined [coordinator and manager responsibilities](docs/user-personas.md) and wrote [acceptance cases](docs/acceptance-criteria.md) for ambiguous requests, stale approvals and duplicate reminders. These are hypotheses for a pilot.
2. **Created a realistic test environment.** I assembled [synthetic conversations](data/messages.jsonl) covering routine requests, complaints, conflicting instructions and spam. Evaluation answers stay outside the application.
3. **Built the employee workspace.** I connected a [Next.js and TypeScript frontend](apps/web) to [FastAPI](services/main.py). Staff can search conversations, inspect missing details, edit drafts and see who needs to review them.
4. **Grounded replies in company rules.** I implemented [retrieval](services/rag.py) and [draft generation](services/intelligence/generate.py). For example, a customer asking about interior windows needs an eligibility check before a price commitment.
5. **Protected the approval decision.** I tied approval to a specific revision. An edit or a new customer reply invalidates it. I also built a [separate follow-up simulator](services/engagement.py) to test deadlines and cancellation after a reply.
6. **Tested failure cases.** I exercised employee permissions and tenant isolation on disposable PostgreSQL with pgvector. I tested the public checkout using [pytest](services/test_reviews.py) and [Playwright](apps/web/tests/demo.spec.ts), including duplicate actions and unsaved edits.

## A failure that changed the design

The sample inbox could contain an approved draft before analysis had flagged an unclear appointment date. In a local audit of 400 development and validation messages, I found 112 cases requiring escalation that lacked an initial hold. Seventeen had preloaded approvals and six had reminders.

I moved the date check into the approval and scheduling paths and corrected the sample data initialization. On a fresh run, **all 112 blocked ordinary approval, with zero approvals or reminders left in that group**. Previously saved databases still need reconciliation. [See the regression test](services/test_audit.py) and [case study, page 3](docs/portfolio/ReplyFlow-AI-Case-Study.pdf#page=3).

## Five reliability improvements

Before a pilot, I wanted to know what would happen if a policy was restricted, a ticket changed during review or a provider timed out. I built a separate [local lab](docs/field-lab.md) so I could reproduce those conditions without touching a customer mailbox.

| Product question | What I built | Evidence and limits |
| --- | --- | --- |
| Can an employee see another team's policy? | [Tenant and role checks in PostgreSQL](supabase/migrations/20261226000001_document_access.sql) | [32 search cases](checks/public-cases.jsonl) returned 16 authorized citations and 16 neutral responses. No restricted passage appeared. |
| Can an assistant change a ticket on its own? | [MCP proposals and human review](services/field/actions.py) | [Tests](services/test_field.py) exercise the approval boundary. A stale proposal cannot overwrite a newer decision. The tickets are local. |
| Could a migration create unwanted reminders? | [Side-by-side eligibility checks](services/field/migration.py) | All 500 synthetic decisions matched. One deliberately changed result blocked the migration check. |
| Is cheaper routing worth the trade-off? | [Routing, caching and fallback](services/field/router.py) | Across 1,000 simulated requests, modeled cost fell 44% while p95 stayed at 220 ms. [Experiment details](#routing-experiment) |
| How would I catch a regression before release? | [Pull request checks](.github/workflows/quality.yml) | The [grader](services/field/gate.py) runs 32 retrieval and 37 inquiry checks. An exterior-window case exposed a classification error. [Failure analysis](docs/field/postmortem.md) |

The [recorded local run](docs/field/results.json) passed all 69 checks with a p95 of 25.76 ms. This measures the offline checks on one machine. The routing experiment below uses a separate simulated clock.

### Routing experiment

I replayed the same 500 messages twice, with injected timeouts and transient failures. Both tiers use local rules. Costs and elapsed times below come from a virtual provider model.

| Metric per 1,000 synthetic requests | Baseline | Routed |
| --- | ---: | ---: |
| Small-tier completions | 0 | 199 (19.9%) |
| Cache hits | 0 | 199 (19.9%) |
| Successful fallback responses | Disabled | 160/160 |
| Unresolved simulated provider failures | 60 | 0 |
| Virtual p95 latency | 220 ms | 220 ms |
| Modeled cost units | 10,000 | 5,601 |

The model used **44% fewer cost units** with **no p95 improvement**. Fallback counts include requests that bypassed the failing provider. No live cost savings or customer outcomes have been measured.

### Test history

| Local verification | Result | Scope |
| --- | --- | --- |
| Public project with the lab | **256 passed, 0 failed, 8 skipped** | 244 Python and 12 browser tests. The 69 contract checks are included. Eight require private files. |
| Original application | **180 public tests passed, 188 with private files** | Historical baseline before the five reliability improvements. |
| Offline response grading | **386 of 400 cleared** | Fourteen wording flags remain. [Recorded scores](services/snapshot.json) use mock rules. |

The [original revision](https://github.com/Ani-107/ReplyFlow-AI/commit/b06ee1beb7f9d2852d4d392e271738bb47d88f10) remains available. The browser run used the existing local frontend build. [Verification notes](docs/portfolio/README.md#6-test-the-limits-of-the-prototype) explain the limits of the evaluation.

**Next decision.** I would connect the approved draft, delivery receipt and reminder cancellation to one inquiry before a supervised pilot. I would then test whether median first-response time falls by 25% without an increase at the 90th percentile or any unauthorized sends. These are proposed targets. No live customer outcomes have been measured.

## Run locally

Use Python 3.12, Node.js 24 and npm. From the repository root, create a virtual environment with `python -m venv .venv`. Activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux.

**Terminal 1** — start FastAPI using the default mock settings.

```sh
python -m pip install -r services/requirements.txt
python -m uvicorn main:app --app-dir services --host 127.0.0.1 --port 8000
```

**Terminal 2** — start Next.js.

```sh
cd apps/web
npm ci
npm run build
npm start
```

Open [the workspace](http://127.0.0.1:3000). Check [API readiness](http://127.0.0.1:8000/health/ready) if the inbox does not load. No database migration is required for SQLite mode.

<details>
<summary><b>Architecture and integration status</b></summary>

```mermaid
flowchart LR
    UI[Next.js workspace] --> API[FastAPI]
    API --> KB[Policy retrieval]
    API --> Review[Approval rules]
    API --> Jobs[Follow-up simulator]
    API --> DB[(Local SQLite)]
    API -. Optional .-> PG[(PostgreSQL and pgvector)]
    Review --> Human[Employee decision]
    Jobs --> Events[Simulated delivery events]
```

Local classification uses deterministic rules and draft templates. The repository includes [OpenAI adapters](services/intelligence) and [Supabase migrations](supabase/migrations). Live model performance, hosted authentication and production operations remain unverified. Gmail is deferred. Keep live providers and real scheduling disabled.

</details>

<details>
<summary><b>Test commands and release controls</b></summary>

With the virtual environment active, run `python -m pytest -q -rs` from the root. From `apps/web`, run `npm run lint` and `npx tsc --noEmit` after building. For `npm test`, keep the web server running on port 3000, activate the Python environment in the test terminal, install Chrome and leave port 8127 free for the isolated test backend.

Private answer keys, split assignments, benchmark reports and generators are excluded. Seven Python checks and one browser case require those files and skip in the public checkout. The bundled score snapshot describes synthetic offline rules. It provides no live model or customer performance guarantee.

[Pull request checks](.github/workflows/quality.yml) cover the field lab. [Manual checks](.github/workflows/ci.yml) also cover the frontend build. Neither workflow deploys. Never commit customer records, local credentials or private evaluation files.

</details>
